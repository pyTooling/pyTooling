# ==================================================================================================================== #
#             _____           _ _             _____                   _             _ _   _ ___                        #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _|_   _|__ _ __ _ __ ___ (_)_ __   __ _| | | | |_ _|                       #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |/ _ \ '__| '_ ` _ \| | '_ \ / _` | | | | || |                        #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| |  __/ |  | | | | | | | | | | (_| | | |_| || |                        #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_|\___|_|  |_| |_| |_|_|_| |_|\__,_|_|\___/|___|                       #
# |_|    |___/                          |___/                                                                          #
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
A set of helpers to implement a text user interface (TUI) in a terminal.

Colors need the optional package colorama (extra ``terminal``); without it, the output is uncolored text.

.. seealso::

   :mod:`pyTooling.Attributes.ArgParse`
      |rarr| Declaring the commands and options the application accepts.
   :mod:`pyTooling.CLIAbstraction`
      |rarr| Calling other programs from such an application.
   :mod:`pyTooling.Warning`
      |rarr| Collecting warnings that the application then writes.
"""
from __future__             import annotations

from datetime               import datetime
from enum                   import Enum, unique
from io                     import TextIOWrapper
from os                     import getenv
from sys                    import stdin, stdout, stderr
from types                  import ModuleType
from typing                 import TYPE_CHECKING, NoReturn, Any, Optional as Nullable, Callable, ClassVar, Protocol

from pyTooling.Decorators   import export, readonly, InheritDocString
from pyTooling.MetaClasses  import ExtendedType, mixin
from pyTooling.Exceptions   import MissingDependencyError, PlatformNotSupportedError, ExceptionBase
from pyTooling.Common       import lastItem, getFullyQualifiedName
from pyTooling.Platform     import Platform
from pyTooling.Versioning   import PythonVersion

if TYPE_CHECKING:
	from argparse             import ArgumentError

	from pyTooling.Table      import Table
	from pyTooling.Table.Text import TextRenderer


@export
class TerminalBaseApplication(metaclass=ExtendedType, slots=True, singleton=True):
	"""
	The class offers a basic terminal application base-class.

	It offers basic colored output via :gh:`colorama <tartley/colorama>` as well as retrieving the
	terminal's width.
	"""

	COMMAND_LINE_ERROR_EXIT_CODE:        ClassVar[int] = 2                                 #: Return code, if the command line is wrong, e.g. a mistyped command - see :meth:`PrintArgumentError`. See :ref:`TERM/ExitCodes`.
	BROKEN_PIPE_EXIT_CODE:               ClassVar[int] = 141                               #: Return code (128 + ``SIGPIPE``), if the reader of ``STDOUT`` closed the pipe, e.g. ``| head`` - see :meth:`ExitOnBrokenPipe`. See :ref:`TERM/ExitCodes`.
	NOT_IMPLEMENTED_EXCEPTION_EXIT_CODE: ClassVar[int] = 240                               #: Return code, if unimplemented methods or code sections were called. See :ref:`TERM/ExitCodes`.
	UNHANDLED_EXCEPTION_EXIT_CODE:       ClassVar[int] = 241                               #: Return code, if an unhandled exception reached the topmost exception handler. See :ref:`TERM/ExitCodes`.
	MISSING_DEPENDENCY_EXIT_CODE:        ClassVar[int] = MissingDependencyError.EXIT_CODE  #: Return code (242), if an optional dependency is missing; the value lives on the exception - see :meth:`PrintMissingDependencyError`. See :ref:`TERM/ExitCodes`.
	FATAL_EXIT_CODE:                     ClassVar[int] = 255                               #: Return code for fatal exits. See :ref:`TERM/ExitCodes`.
	INDENT:                              ClassVar[str] = "  "                              #: Indentation. Default: ``"  "`` (2 spaces)
	DUNDER_MODULE:                       ClassVar[Nullable[ModuleType]] = None             #: Module declaring the application's dunder variables, e.g. ``__version__``, read by :meth:`TerminalApplication._PrintVersion` and the exception printers. Default: ``None``, i.e. none declared.

	try:
		from colorama import Fore as Foreground
		FOREGROUND: ClassVar[dict[str, str]] = {
			"RED":          Foreground.LIGHTRED_EX,
			"DARK_RED":		  Foreground.RED,
			"GREEN":        Foreground.LIGHTGREEN_EX,
			"DARK_GREEN":   Foreground.GREEN,
			"YELLOW":       Foreground.LIGHTYELLOW_EX,
			"DARK_YELLOW":  Foreground.YELLOW,
			"MAGENTA":      Foreground.LIGHTMAGENTA_EX,
			"BLUE":         Foreground.LIGHTBLUE_EX,
			"DARK_BLUE":    Foreground.BLUE,
			"CYAN":         Foreground.LIGHTCYAN_EX,
			"DARK_CYAN":    Foreground.CYAN,
			"GRAY":         Foreground.WHITE,
			"DARK_GRAY":    Foreground.LIGHTBLACK_EX,
			"WHITE":        Foreground.LIGHTWHITE_EX,
			"NOCOLOR":      Foreground.RESET,

			"HEADLINE":     Foreground.LIGHTMAGENTA_EX,
			"ERROR":        Foreground.LIGHTRED_EX,
			"WARNING":      Foreground.LIGHTYELLOW_EX
		}                 #: Terminal colors
		del Foreground
	except ImportError:  # pragma: no cover
		FOREGROUND: ClassVar[dict[str, str]] = {
			"RED":         "",
			"DARK_RED":    "",
			"GREEN":       "",
			"DARK_GREEN":  "",
			"YELLOW":      "",
			"DARK_YELLOW": "",
			"MAGENTA":     "",
			"BLUE":        "",
			"DARK_BLUE":   "",
			"CYAN":        "",
			"DARK_CYAN":   "",
			"GRAY":        "",
			"DARK_GRAY":   "",
			"WHITE":       "",
			"NOCOLOR":     "",

			"HEADLINE":    "",
			"ERROR":       "",
			"WARNING":     ""
		}               #: Terminal colors

	_stdin:        TextIOWrapper   #: STDIN
	_stdout:       TextIOWrapper   #: STDOUT
	_stderr:       TextIOWrapper   #: STDERR
	_stdoutColors: dict[str, str]  #: Colors of messages written to ``STDOUT``: :attr:`FOREGROUND` or empty strings.
	_stderrColors: dict[str, str]  #: Colors of messages written to ``STDERR``: :attr:`FOREGROUND` or empty strings.
	_width:        int             #: Terminal width in characters
	_height:       int             #: Terminal height in characters

	def __init__(self) -> None:
		"""
		Initialize a terminal.

		If the Python package `colorama <https://pypi.org/project/colorama/>`_ [#f_colorama]_ is available, then initialize
		it for colored outputs.

		Messages written to ``STDOUT`` are colored, if ``STDOUT`` is a terminal; messages written to ``STDERR`` are
		colored, if ``STDERR`` is a terminal. A non-empty environment variable ``NO_COLOR`` [#f_nocolor]_ switches colors
		off for both streams, otherwise a non-empty environment variable ``FORCE_COLOR`` [#f_forcecolor]_ switches them
		on for both streams.

		If ``STDOUT`` or ``STDERR`` is no terminal, e.g. a pipe or a file, the stream is reconfigured to write UTF-8.

		.. [#f_colorama] Colorama on GitHub: :gh:`tartley/colorama`
		.. [#f_nocolor] NO_COLOR: https://no-color.org/
		.. [#f_forcecolor] FORCE_COLOR: https://force-color.org/
		"""

		self._stdin =  stdin
		self._stdout = stdout
		self._stderr = stderr
		if isinstance(stdout, TextIOWrapper) and not stdout.isatty():
			stdout.reconfigure(encoding="utf-8")

		if isinstance(stderr, TextIOWrapper) and not stderr.isatty():
			stderr.reconfigure(encoding="utf-8")

		if stdout.isatty():
			self.InitializeColors()
		else:
			self.UninitializeColors()

		uncolored = dict.fromkeys(self.FOREGROUND, "")
		if getenv("NO_COLOR", "") != "":
			self._stdoutColors = uncolored
			self._stderrColors = uncolored
		elif getenv("FORCE_COLOR", "") != "":
			self._stdoutColors = self.FOREGROUND
			self._stderrColors = self.FOREGROUND
		else:
			self._stdoutColors = self.FOREGROUND if stdout.isatty() else uncolored
			self._stderrColors = self.FOREGROUND if stderr.isatty() else uncolored

		self._width, self._height = self.GetTerminalSize()

	def InitializeColors(self) -> bool:
		"""
		Initialize the terminal for color support by :gh:`colorama <tartley/colorama>`.

		:returns: True, if 'colorama' package could be imported and initialized.
		"""
		try:
			from colorama import init

			init()
			return True
		except ImportError:  # pragma: no cover
			return False

	def UninitializeColors(self) -> bool:
		"""
		Uninitialize the terminal for color support by :gh:`colorama <tartley/colorama>`.

		:returns: True, if 'colorama' package could be imported and uninitialized.
		"""
		try:
			from colorama import deinit

			deinit()
			return True
		except ImportError:  # pragma: no cover
			return False

	@readonly
	def Width(self) -> int:
		"""
		Read-only property to access the terminal's width.

		:returns: The terminal window's width in characters.
		"""
		return self._width

	@readonly
	def Height(self) -> int:
		"""
		Read-only property to access the terminal's height.

		:returns: The terminal window's height in characters.
		"""
		return self._height

	@readonly
	def StdOutColors(self) -> dict[str, str]:
		"""
		Read-only property to access the colors of messages written to ``STDOUT`` (:attr:`_stdoutColors`).

		Every color is an empty string, if colors are switched off for ``STDOUT``.

		:returns: The color palette used for ``STDOUT``.
		"""
		return self._stdoutColors

	@readonly
	def StdErrColors(self) -> dict[str, str]:
		"""
		Read-only property to access the colors of messages written to ``STDERR`` (:attr:`_stderrColors`).

		Every color is an empty string, if colors are switched off for ``STDERR``.

		:returns: The color palette used for ``STDERR``.
		"""
		return self._stderrColors

	@staticmethod
	def GetTerminalSize() -> tuple[int, int]:
		"""
		Returns the terminal size as tuple (width, height) for Windows, macOS (Darwin), Linux, cygwin (Windows), MinGW32/64 (Windows).

		:returns:                          A 2-tuple consisting of:

		                                   * The terminal's width in characters; ``80``, if the size couldn't be determined.
		                                   * The terminal's height in characters; ``25``, if the size couldn't be
		                                     determined.
		:raises PlatformNotSupportedError: When a platform is not yet supported.
		"""
		platform = Platform()
		if platform.IsNativeWindows:
			size = TerminalBaseApplication.__GetTerminalSizeOnWindows()
		elif (platform.IsNativeLinux or platform.IsNativeFreeBSD or platform.IsNativeMacOS or platform.IsMinGW32OnWindows or platform.IsMinGW64OnWindows
					or platform.IsUCRT64OnWindows or platform.IsCygwin32OnWindows or platform.IsClang64OnWindows):
			size = TerminalBaseApplication.__GetTerminalSizeOnLinux()
		else:  # pragma: no cover
			raise PlatformNotSupportedError(f"Platform '{platform}' not yet supported.")

		if size is None:   # pragma: no cover
			size = (80, 25)  # default size

		return size

	@staticmethod
	def __GetTerminalSizeOnWindows() -> Nullable[tuple[int, int]]:
		"""
		Returns the current terminal window's size for Windows.

		``kernel32.dll:GetConsoleScreenBufferInfo()`` is used to retrieve the information.

		:returns: A 2-tuple consisting of:

		          * The terminal's width in characters.
		          * The terminal's height in characters.

		          Or ``None``, if the size couldn't be determined.
		"""
		try:
			from ctypes import windll, create_string_buffer
			from struct import unpack as struct_unpack

			hStdError =    windll.kernel32.GetStdHandle(-12)                  # stderr handle = -12
			stringBuffer = create_string_buffer(22)
			result =       windll.kernel32.GetConsoleScreenBufferInfo(hStdError, stringBuffer)
			if result:
				bufx, bufy, curx, cury, wattr, left, top, right, bottom, maxx, maxy = struct_unpack("hhhhHhhhhhh", stringBuffer.raw)
				width =  right - left + 1
				height = bottom - top + 1
				return width, height
		except ImportError:
			pass

		return None
		# return Terminal.__GetTerminalSizeWithTPut()

	# @staticmethod
	# def __GetTerminalSizeWithTPut() -> tuple[int, int]:
	# 	"""
	# 	Returns the current terminal window's size for Windows.
	#
	# 	``tput`` is used to retrieve the information.
	#
	# 	:returns: A tuple containing width and height of the terminal's size in characters.
	# 	"""
	# 	from subprocess import check_output
	#
	# 	try:
	# 		width =  int(check_output(("tput", "cols")))
	# 		height = int(check_output(("tput", "lines")))
	# 		return (width, height)
	# 	except:
	# 		pass

	@staticmethod
	def __GetTerminalSizeOfFileDescriptor(fd: int) -> Nullable[tuple[int, int]]:
		"""
		Get window size of a file descriptor.

		Call `ioctl` with ``TIOCGWINSZ`` (GetWindowsSize) for the given file descriptor.

		:param fd: File descriptor to query.
		:returns:  A 2-tuple consisting of:

		           * The terminal's width in characters.
		           * The terminal's height in characters.

		           Or ``None``, if the size couldn't be determined.
		"""
		try:
			from array import array
			from fcntl import ioctl
			from termios import TIOCGWINSZ
		except ImportError:
			return None

		# Allocate an array of 4x unsigned short (C struct)
		# H = unsigned short (16-bit)
		buffer = array('H', [0, 0, 0, 0])  # rows, columns, x-pixels, y-pixels
		try:
			ioctl(fd, TIOCGWINSZ, buffer, True)
			return buffer[1], buffer[0]
		except OSError:
			return None

	@staticmethod
	def __GetTerminalSizeOnLinux() -> Nullable[tuple[int, int]]:
		"""
		Returns the current terminal window's size for Linux.

		``ioctl(TIOCGWINSZ)`` is used to retrieve the information. As a fallback, environment variables ``COLUMNS`` and
		``LINES`` are checked.

		:returns: A 2-tuple consisting of:

		          * The terminal's width in characters.
		          * The terminal's height in characters.

		          Or ``None``, if the size couldn't be determined.
		"""
		# STDIN, STDOUT, STDERR
		for fd in range(3):
			if (size := TerminalBaseApplication.__GetTerminalSizeOfFileDescriptor(fd)) is not None:
				return size

		# Fallback
		fd = None
		try:
			from os import open, close, ctermid, O_RDONLY

			fd = open(ctermid(), O_RDONLY)
			if (size := TerminalBaseApplication.__GetTerminalSizeOfFileDescriptor(fd)) is not None:
				return size
		except (ImportError, OSError):
			# ImportError - If ctermid is not available (e.g. MSYS2)
			# OSError     - If ctermid() or open() fails
			pass
		finally:
			if fd is not None:
				try:
					close(fd)
				except OSError:
					pass

		# Fall-fallback
		try:
			columns = int(getenv("COLUMNS"))
			lines =   int(getenv("LINES"))
			return columns, lines
		except TypeError:
			pass

		return None

	def WriteToStdOut(self, message: str) -> int:
		"""
		Low-level method for writing to ``STDOUT``.

		:param message: Message to write to ``STDOUT``.
		:returns:       Number of written characters.
		"""
		return self._stdout.write(message)

	def WriteLineToStdOut(self, message: str, end: str = "\n") -> int:
		"""
		Low-level method for writing to ``STDOUT``.

		:param message: Message to write to ``STDOUT``.
		:param end:     Optional, use newline character. Default: ``\\n``.
		:returns:       Number of written characters.
		"""
		return self._stdout.write(message + end)

	def WriteToStdErr(self, message: str) -> int:
		"""
		Low-level method for writing to ``STDERR``.

		:param message: Message to write to ``STDERR``.
		:returns:       Number of written characters.
		"""
		return self._stderr.write(message)

	def WriteLineToStdErr(self, message: str, end: str = "\n") -> int:
		"""
		Low-level method for writing to ``STDERR``.

		:param message: Message to write to ``STDERR``.
		:param end:     Optional, use newline character. Default: ``\\n``.
		:returns:       Number of written characters.
		"""
		return self._stderr.write(message + end)

	def FatalExit(self, returnCode: int = 0) -> NoReturn:
		"""
		Exit the terminal application by uninitializing color support and returning a fatal Exit code.

		.. seealso::

		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.

		:param returnCode: Optional, return code for application exit.
		"""
		self.Exit(self.FATAL_EXIT_CODE if returnCode == 0 else returnCode)

	def Exit(self, returnCode: int = 0) -> NoReturn:
		"""
		Exit the terminal application by uninitializing color support and returning an Exit code.

		``STDOUT`` is flushed first: if its reader closed the pipe meanwhile, e.g. ``| head``, the application exits
		quietly with :attr:`BROKEN_PIPE_EXIT_CODE` (see :meth:`ExitOnBrokenPipe`) instead of an error message at the end of
		the interpreter.

		.. seealso::

		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.

		:param returnCode: Optional, return code for application exit.
		"""
		try:
			self._stdout.flush()
		except BrokenPipeError:
			self.ExitOnBrokenPipe()

		self.UninitializeColors()
		exit(returnCode)

	def ExitOnBrokenPipe(self) -> NoReturn:
		"""
		Exit the terminal application quietly, because the reader of ``STDOUT`` closed the pipe.

		The reader of a pipe closes it early, e.g. ``program | head``: the output just isn't wanted anymore, so nothing is
		written: ``STDOUT`` is pointed to the null device, so the output left in its buffer can't fail again, and the
		application exits with :attr:`BROKEN_PIPE_EXIT_CODE`, as a shell reports for a program ended by ``SIGPIPE``. A
		topmost exception handler calls it for a :exc:`BrokenPipeError`; :meth:`PrintException` calls it, if the error was
		raised while writing to ``STDOUT``.

		.. seealso::

		   `Note on SIGPIPE <https://docs.python.org/3/library/signal.html#note-on-sigpipe>`__
		      |rarr| The recommendation of the Python documentation, which this method follows.
		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.

		:returns: Never - the method exits the application with :attr:`BROKEN_PIPE_EXIT_CODE`.
		"""
		from os import O_WRONLY, devnull, dup2, open as os_open

		try:
			fileDescriptor = self._stdout.fileno()
		except (OSError, ValueError):
			pass
		else:
			dup2(os_open(devnull, O_WRONLY), fileDescriptor)

		self.Exit(self.BROKEN_PIPE_EXIT_CODE)

	def PrintException(self, ex: Exception) -> NoReturn:
		"""
		Prints an exception of type :exc:`Exception` and its traceback.

		The cause is reported like the exception, with its notes, where it was raised and its traceback - for a
		:exc:`~pyTooling.Warning.SupervisedThreadError`, the traceback in the supervised thread.

		If :attr:`DUNDER_MODULE` defines ``__issue_tracker_url__``, the output ends with an invitation to report the bug at
		that URL.

		A :exc:`BrokenPipeError` raised while the application wrote to ``STDOUT`` (:meth:`WriteToStdOut`,
		:meth:`WriteLineToStdOut`) isn't printed: the reader of ``STDOUT`` closed the pipe, so the application exits
		quietly via :meth:`ExitOnBrokenPipe`. Other broken pipes, e.g. to a subprocess, are printed as any exception.

		An :exc:`~argparse.ArgumentError` is a mistake of the user, e.g. a mistyped command, not of the program: it's
		printed by :meth:`PrintArgumentError`.

		.. seealso::

		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.

		:param ex: The exception to print.
		"""
		from argparse  import ArgumentError
		from traceback import walk_tb

		if isinstance(ex, ArgumentError):
			self.PrintArgumentError(ex)

		if isinstance(ex, BrokenPipeError):
			for frame, _ in walk_tb(ex.__traceback__):
				if frame.f_code.co_name in ("WriteToStdOut", "WriteLineToStdOut") and frame.f_locals.get("self") is self:
					self.ExitOnBrokenPipe()

		message = self._ExceptionReport(
			ex,
			"{RED}[FATAL] An unknown or unhandled exception reached the topmost exception handler!{NOCOLOR}\n"
		)
		self.WriteLineToStdErr(message.format(indent=self.INDENT, indent2=self.INDENT * 2, **self._stderrColors))
		self.Exit(self.UNHANDLED_EXCEPTION_EXIT_CODE)

	def _ExceptionReport(self, ex: BaseException, headline: str) -> str:
		"""
		Compose the report of an exception, which reached the topmost exception handler.

		The report names the exception's type, message and notes, and where it was raised; for its cause the same. Both
		tracebacks follow: an exception re-raised in another thread, like a :exc:`~pyTooling.Warning.SupervisedThreadError`,
		was raised by its cause, so the cause's traceback shows where the error happened.

		:param ex:       The exception to report.
		:param headline: The first line of the report.
		:returns:        The report, with placeholders for the indentations and colors.
		"""
		from traceback import format_tb, walk_tb

		escape = self._EscapeBraces

		def location(exception: BaseException) -> str:
			"""
			Nested function naming the function, file and line, where an exception was raised.

			:param exception: The exception.
			:returns:         Function, file and line.
			"""
			frame, sourceLine = lastItem(walk_tb(exception.__traceback__))
			return f"{frame.f_code.co_name}(...) in file '{escape(frame.f_code.co_filename)}' at line {sourceLine}"

		def traceback(exception: BaseException) -> str:
			"""
			Nested function formatting the traceback of an exception, with its braces escaped for :meth:`str.format`.

			:param exception: The exception.
			:returns:         The traceback's lines.
			"""
			return escape("".join(format_tb(exception.__traceback__)))

		exceptionType = getFullyQualifiedName(ex)

		message  = headline
		message += f"{{indent}}{{YELLOW}}Exception type:{{NOCOLOR}}       {{DARK_RED}}{exceptionType}{{NOCOLOR}}\n"
		message += f"{{indent}}{{YELLOW}}Exception message:{{NOCOLOR}}    {{RED}}{escape(str(ex))}{{NOCOLOR}}\n"

		if hasattr(ex, "__notes__") and len(ex.__notes__) > 0:
			note = next(iterator := iter(ex.__notes__))
			message += f"{{indent}}{{YELLOW}}Notes:{{NOCOLOR}}                {{DARK_CYAN}}{escape(note)}{{NOCOLOR}}\n"
			for note in iterator:
				message += f"{{indent}}                      {{DARK_CYAN}}{escape(note)}{{NOCOLOR}}\n"

		message += f"{{indent}}{{YELLOW}}Caused in:{{NOCOLOR}}            {location(ex)}\n"

		if (cause := ex.__cause__) is not None:
			causeType = getFullyQualifiedName(cause)

			message += f"{{indent2}}{{DARK_YELLOW}}Caused by ex. type:{{NOCOLOR}} {{DARK_RED}}{causeType}{{NOCOLOR}}\n"
			message += f"{{indent2}}{{DARK_YELLOW}}Caused by message:{{NOCOLOR}}  {{RED}}{escape(str(cause))}{{NOCOLOR}}\n"

			if hasattr(cause, "__notes__") and len(cause.__notes__) > 0:
				note = next(iterator := iter(cause.__notes__))
				message += f"{{indent2}}{{DARK_YELLOW}}Notes:{{NOCOLOR}}              {{DARK_CYAN}}{escape(note)}{{NOCOLOR}}\n"
				for note in iterator:
					message += f"{{indent2}}                    {{DARK_CYAN}}{escape(note)}{{NOCOLOR}}\n"

			if cause.__traceback__ is not None:
				message += f"{{indent2}}{{DARK_YELLOW}}Caused in:{{NOCOLOR}}          {location(cause)}\n"

		message += f"{{indent}}{{RED}}{'-' * 120}{{NOCOLOR}}\n"
		message += traceback(ex)
		if cause is not None and cause.__traceback__ is not None:
			message += f"{{indent}}{{RED}}{'-' * 120}{{NOCOLOR}}\n"
			message += "{indent}{YELLOW}Traceback of the cause:{NOCOLOR}\n"
			message += traceback(cause)
		message += f"{{indent}}{{RED}}{'-' * 120}{{NOCOLOR}}"

		if (issueTrackerURL := getattr(self.DUNDER_MODULE, "__issue_tracker_url__", None)) is not None:
			message += f"\n{{indent}}{{DARK_CYAN}}Please report this bug at GitHub: {issueTrackerURL}{{NOCOLOR}}\n"
			message += f"{{indent}}{{RED}}{'-' * 120}{{NOCOLOR}}"

		return message

	@staticmethod
	def _EscapeBraces(text: str) -> str:
		"""
		Escape the braces in a text, which becomes part of a format string.

		:param text: The text.
		:returns:    The text, which :meth:`str.format` returns unchanged.
		"""
		return text.replace("{", "{{").replace("}", "}}")

	def PrintArgumentError(self, ex: ArgumentError) -> NoReturn:
		"""
		Print a mistake in the command line.

		A mistyped command or option is a mistake of the user, so this printer does **not** report a bug: there is no
		traceback, and no invitation to open an issue. The message is followed by the exception's notes: the usage of the
		parser, which :meth:`ArgParseHelperMixin.Run() <pyTooling.Attributes.ArgParse.ArgParseHelperMixin.Run>` adds.

		:param ex: The exception to print.
		:returns:  Never - the method exits the application with :attr:`COMMAND_LINE_ERROR_EXIT_CODE`.

		.. seealso::

		   :meth:`PrintException`
		      |rarr| Print an unhandled exception and its traceback.
		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.
		"""
		message = f"{{RED}}[ERROR] {self._EscapeBraces(str(ex))}{{NOCOLOR}}"
		for note in getattr(ex, "__notes__", ()):
			for line in note.splitlines():
				message += f"\n{{indent}}{self._EscapeBraces(line)}"

		self.WriteLineToStdErr(message.format(indent=self.INDENT, **self._stderrColors))
		self.Exit(self.COMMAND_LINE_ERROR_EXIT_CODE)

	def PrintMissingDependencyError(self, ex: MissingDependencyError) -> NoReturn:
		"""
		Print a missing optional dependency and the command lines installing it.

		Unlike the other printers, this one does **not** report a bug: there is no traceback, and no invitation to
		open an issue, because nothing is wrong with the program - a package it can use is not installed. The message
		names the missing package and every installation option the exception carries
		(:attr:`~pyTooling.Exceptions.MissingDependencyError.InstallCommands`).

		.. attention::

		   A dependency missing while a module is imported raises before an application object exists, so this method
		   cannot report that case. An application that wants to survive it catches the exception around its own imports
		   and prints the commands directly:

		   .. code-block:: python

		      from pyTooling.Exceptions import MissingDependencyError

		      try:
		        from myPackage.Plotting import Plot
		      except MissingDependencyError as ex:
		        print(f"{ex}\\n" + "\\n".join(f"  {command}" for command in ex.InstallCommands))
		        raise SystemExit(MissingDependencyError.EXIT_CODE) from ex

		:param ex: The exception to print.
		:returns:  Never - the method exits the application with :attr:`MISSING_DEPENDENCY_EXIT_CODE`.

		.. seealso::

		   :meth:`PrintException`
		      |rarr| Print an unhandled exception and its traceback.
		   :meth:`PrintNotImplementedError`
		      |rarr| Print a call to an unimplemented function or abstract method.
		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.
		"""
		message  = "{RED}[MISSING DEPENDENCY] An optional dependency is not installed!{NOCOLOR}\n"
		message += f"{{indent}}{{YELLOW}}Missing package:{{NOCOLOR}}      {{DARK_RED}}{ex.Dependency}{{NOCOLOR}}\n"

		commands = iter(ex.InstallCommands)
		message += f"{{indent}}{{YELLOW}}Install it with:{{NOCOLOR}}      {{DARK_CYAN}}{next(commands)}{{NOCOLOR}}\n"
		for command in commands:
			message += f"{{indent}}                      {{DARK_CYAN}}{command}{{NOCOLOR}}\n"

		if (cause := ex.__cause__) is not None:
			causeMessage = self._EscapeBraces(str(cause))
			message += f"{{indent}}{{YELLOW}}Caused by:{{NOCOLOR}}            {{RED}}{causeMessage}{{NOCOLOR}}\n"

		self.WriteLineToStdErr(message.format(indent=self.INDENT, indent2=self.INDENT * 2, **self._stderrColors))
		self.Exit(self.MISSING_DEPENDENCY_EXIT_CODE)

	def PrintNotImplementedError(self, ex: NotImplementedError) -> NoReturn:
		"""
		Prints a not-implemented exception of type :exc:`NotImplementedError`.

		If :attr:`DUNDER_MODULE` defines ``__issue_tracker_url__``, the output ends with an invitation to report the bug at
		that URL.

		.. seealso::

		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.

		:param ex: The exception to print.
		"""
		from traceback import walk_tb

		frame, sourceLine = lastItem(walk_tb(ex.__traceback__))
		escape =   self._EscapeBraces
		filename = escape(frame.f_code.co_filename)
		funcName = frame.f_code.co_name

		message  = "{RED}[NOT IMPLEMENTED] An unimplemented function or abstract method was called!{NOCOLOR}\n"
		message += f"{{indent}}{{YELLOW}}Function or method:{{NOCOLOR}}   {{DARK_RED}}{funcName}(...){{NOCOLOR}}\n"
		message += f"{{indent}}{{YELLOW}}Exception message:{{NOCOLOR}}    {{RED}}{escape(str(ex))}{{NOCOLOR}}\n"

		if hasattr(ex, "__notes__") and len(ex.__notes__) > 0:
			note = next(iterator := iter(ex.__notes__))
			message += f"{{indent}}{{YELLOW}}Notes:{{NOCOLOR}}                {{DARK_CYAN}}{escape(note)}{{NOCOLOR}}\n"
			for note in iterator:
				message += f"{{indent}}                      {{DARK_CYAN}}{escape(note)}{{NOCOLOR}}\n"

		message += f"{{indent}}{{YELLOW}}Caused in:{{NOCOLOR}}            {funcName}(...) in file '{filename}' at line {sourceLine}\n"

		if (issueTrackerURL := getattr(self.DUNDER_MODULE, "__issue_tracker_url__", None)) is not None:
			message += f"\n{{indent}}{{DARK_CYAN}}Please report this bug at GitHub: {issueTrackerURL}{{NOCOLOR}}\n"
			message += f"{{indent}}{{RED}}{'-' * 120}{{NOCOLOR}}"

		self.WriteLineToStdErr(message.format(indent=self.INDENT, indent2=self.INDENT * 2, **self._stderrColors))
		self.Exit(self.NOT_IMPLEMENTED_EXCEPTION_EXIT_CODE)

	def PrintExceptionBase(self, ex: Exception) -> NoReturn:
		"""
		Prints an exception of type :exc:`~pyTooling.Exceptions.ExceptionBase` and its traceback.

		The cause is reported like the exception, with its notes, where it was raised and its traceback - for a
		:exc:`~pyTooling.Warning.SupervisedThreadError`, the traceback in the supervised thread.

		If :attr:`DUNDER_MODULE` defines ``__issue_tracker_url__``, the output ends with an invitation to report the bug at
		that URL.

		.. seealso::

		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.

		:param ex: The exception to print.
		"""
		message = self._ExceptionReport(
			ex,
			"{RED}[FATAL] A known but unhandled exception reached the topmost exception handler!{NOCOLOR}\n"
		)
		self.WriteLineToStdErr(message.format(indent=self.INDENT, indent2=self.INDENT * 2, **self._stderrColors))
		self.Exit(self.UNHANDLED_EXCEPTION_EXIT_CODE)


@export
@unique
class Severity(Enum):
	"""Logging message severity levels."""

	Exception =      120    #: Unhandled exception messages
	ExceptionCause = 115    #: Exception cause
	ExceptionNote =  110    #: Exception notes
	Fatal =          100    #: Fatal messages
	Error =           80    #: Error messages
	ErrorNote =       75    #: Error notes
	Quiet =           70    #: Always visible messages, even in quiet mode.

	Critical =        60    #: Critical messages
	CriticalNote =    55    #: Critical notes
	Warning =         50    #: Warning messages
	WarningNote =     45    #: Warning notes
	Silent =          40    #: Severity level for silenced messages.

	Info =            20    #: Informative messages
	Normal =          10    #: Normal messages
	DryRun =           8    #: Messages visible in a dry-run
	Verbose =          5    #: Verbose messages
	Debug =            2    #: Debug messages
	All =              0    #: All messages

	def __hash__(self) -> int:
		"""
		Compute a hash of the severity level, so it can be used as a key in a dictionary.

		:returns: Hash of the severity level's name.
		"""
		return hash(self.name)

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two Severity instances (severity level) for equality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both severity levels are equal.
		:raises TypeError: If operand ``other`` is not of type :class:`Severity`.
		"""
		if isinstance(other, Severity):
			return self.value == other.value
		else:
			ex = TypeError("Second operand is not supported by == operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Severity")
			raise ex

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two Severity instances (severity level) for inequality.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both severity levels are unequal.
		:raises TypeError: If operand ``other`` is not of type :class:`Severity`.
		"""
		if isinstance(other, Severity):
			return self.value != other.value
		else:
			ex = TypeError("Second operand is not supported by != operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Severity")
			raise ex

	def __lt__(self, other: Any) -> bool:
		"""
		Compare two Severity instances (severity level) for less-than.

		:param other:      Operand to compare against.
		:returns:          ``True``, if severity levels is less than other severity level.
		:raises TypeError: If operand ``other`` is not of type :class:`Severity`.
		"""
		if isinstance(other, Severity):
			return self.value < other.value
		else:
			ex = TypeError("Second operand is not supported by < operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Severity")
			raise ex

	def __le__(self, other: Any) -> bool:
		"""
		Compare two Severity instances (severity level) for less-than-or-equal.

		:param other:      Operand to compare against.
		:returns:          ``True``, if severity levels is less than or equal other severity level.
		:raises TypeError: If operand ``other`` is not of type :class:`Severity`.
		"""
		if isinstance(other, Severity):
			return self.value <= other.value
		else:
			ex = TypeError("Second operand is not supported by <= operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Severity")
			raise ex

	def __gt__(self, other: Any) -> bool:
		"""
		Compare two Severity instances (severity level) for greater-than.

		:param other:      Operand to compare against.
		:returns:          ``True``, if severity levels is greater than other severity level.
		:raises TypeError: If operand ``other`` is not of type :class:`Severity`.
		"""
		if isinstance(other, Severity):
			return self.value >	other.value
		else:
			ex = TypeError("Second operand is not supported by > operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Severity")
			raise ex

	def __ge__(self, other: Any) -> bool:
		"""
		Compare two Severity instances (severity level) for greater-than-or-equal.

		:param other:      Operand to compare against.
		:returns:          ``True``, if severity levels is greater than or equal other severity level.
		:raises TypeError: If operand ``other`` is not of type :class:`Severity`.
		"""
		if isinstance(other, Severity):
			return self.value >= other.value
		else:
			ex = TypeError("Second operand is not supported by >= operator.")
			ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
			ex.add_note("Supported types for second operand: Severity")
			raise ex


_Severity = Severity
"""
Alias of :class:`Severity` for annotations in a class with a property named ``Severity``, which the class body binds.
"""


@export
@unique
class Mode(Enum):
	"""Routing modes deciding to which stream (``STDOUT``/``STDERR``) a message of a certain severity is written."""

	TextToStdOut_ErrorsToStdErr = 0  #: Warnings and higher severities to ``STDERR``, except :attr:`Severity.Quiet`.
	AllLinearToStdOut =           1  #: All messages to ``STDOUT``, so the message order is preserved in a log file.
	DataToStdOut_OtherToStdErr =  2  #: All messages to ``STDERR``, leaving ``STDOUT`` for the program's data.


@export
class Line(metaclass=ExtendedType, slots=True):
	"""
	Represents a single message line with a severity and indentation level.
	"""

	_LOG_MESSAGE_FORMAT__: ClassVar[dict[_Severity, str]] = {
		Severity.Exception:     "EXCEPTION: {message}",
		Severity.ExceptionNote: "           > {message}",
		Severity.Fatal:         "FATAL: {message}",
		Severity.Error:         "ERROR: {message}",
		Severity.ErrorNote:     "       > {message}",
		Severity.Quiet:         "{message}",
		Severity.Critical:      "CRITICAL: {message}",
		Severity.CriticalNote:  "          > {message}",
		Severity.Warning:       "WARNING: {message}",
		Severity.WarningNote:   "         > {message}",
		Severity.Info:          "INFO: {message}",
		Severity.Normal:        "{message}",
		Severity.DryRun:        "DRYRUN: {message}",
		Severity.Verbose:       "VERBOSE: {message}",
		Severity.Debug:         "DEBUG: {message}",
	}                           #: Message line formatting rules.

	_timestamp:       datetime   #: Timestamp when the line was created.
	_message:         str        #: Text message (line content).
	_severity:        _Severity  #: Message severity
	_indent:          int        #: Indentation
	_appendLinebreak: bool       #: True, if a trailing linebreak should be added when printing this line object.

	def __init__(
		self,
		message:  str,
		severity: Severity = Severity.Normal,
		*,
		indent:   int = 0,
		appendLinebreak: bool = True
	) -> None:
		"""
		Initialize a line object representing the single-line message.

		:param message:         Message to display.
		:param severity:        Optional, severity level of the message.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, if ``True``, append a line break at the end of the message.
		"""
		self._timestamp =       datetime.now()
		self._severity =        severity
		self._message =         message
		self._indent =          indent
		self._appendLinebreak = appendLinebreak

	@readonly
	def Message(self) -> str:
		"""
		Read-only property to access the line's raw message.

		:returns: Raw message of the line.
		"""
		return self._message

	@readonly
	def Severity(self) -> Severity:
		"""
		Read-only property to access the line's severity level.

		:returns: Severity level of the message line.
		"""
		return self._severity

	@readonly
	def Indent(self) -> int:
		"""
		Read-only property to access the line's indentation level.

		:returns: Indentation level of the message line.
		"""
		return self._indent

	def IndentBy(self, indent: int) -> int:
		"""
		Increase a line's indentation level.

		:param indent: Indentation level added to the current indentation level.
		:returns:      The new indentation level.
		"""
		self._indent = (newIndent := self._indent + indent)
		return newIndent

	@readonly
	def AppendLinebreak(self) -> bool:
		"""
		Read-only property to access if a linebreak is added after the line's message.

		:returns: True, if a linebreak should be added.
		"""
		return self._appendLinebreak

	def __str__(self) -> str:
		"""
		Returns a formatted version of a ``Line`` objects as a string.

		The formatting is defined in :attr:`_LOG_MESSAGE_FORMAT__`.

		:returns: Formatted version of a ``Line`` object.
		"""
		return self._LOG_MESSAGE_FORMAT__[self._severity].format(message=self._message)


@export
@mixin
class ILineTerminal:
	"""A mixin class (interface) to provide class-local terminal writing methods."""

	_terminal: Nullable[TerminalApplication]  #: The terminal application the messages are written to.

	def __init__(self, terminal: Nullable[TerminalApplication] = None) -> None:
		"""
		Mixin initializer.

		:param terminal: Optional, the terminal to write to. If ``None``, every writing method does nothing.
		"""
		self._terminal = terminal

		# FIXME: Alter methods if a terminal is present or set dummy methods

	@readonly
	def Terminal(self) -> Nullable[TerminalApplication]:
		"""
		Read-only property to access the local terminal instance (:attr:`_terminal`).

		:returns: The terminal instance, or ``None`` if no terminal is attached.
		"""
		return self._terminal

	def WriteLine(self, line: Line, condition: bool = True) -> bool:
		"""
		Write a line to the local terminal if ``condition`` is ``True``.

		:param line:      Line object to write.
		:param condition: Optional, write the line only if this condition is ``True``. Default: ``True``.
		:returns:         True, if the line was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteLine(line)
		return False

	# def _TryWriteLine(self, *args: Any, condition: bool = True, **kwargs: Any):
	# 	if (self._terminal is not None) and condition:
	# 		return self._terminal.TryWrite(*args, **kwargs)
	# 	return False

	def WriteFatal(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write a fatal message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteFatal(*args, **kwargs)
		return False

	def WriteError(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write an error message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteError(*args, **kwargs)
		return False

	def WriteCritical(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write a critical warning message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteCritical(*args, **kwargs)
		return False

	def WriteWarning(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write a warning message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteWarning(*args, **kwargs)
		return False

	def WriteInfo(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write an info message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteInfo(*args, **kwargs)
		return False

	def WriteQuiet(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write an always visible message, even in quiet mode, to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteQuiet(*args, **kwargs)
		return False

	def WriteNormal(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write a *normal* message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteNormal(*args, **kwargs)
		return False

	def WriteVerbose(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write a verbose message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteVerbose(*args, **kwargs)
		return False

	def WriteDebug(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write a debug message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteDebug(*args, **kwargs)
		return False

	def WriteDryRun(self, *args: Any, condition: bool = True, **kwargs: Any) -> bool:
		"""
		Write a dry-run message to the local terminal if ``condition`` is ``True``.

		:param args:      Positional parameters forwarded to the terminal's writing method.
		:param condition: Optional, write the message only if this condition is ``True``. Default: ``True``.
		:param kwargs:    Keyword parameters forwarded to the terminal's writing method.
		:returns:         True, if the message was actually written.
		"""
		if (self._terminal is not None) and condition:
			return self._terminal.WriteDryRun(*args, **kwargs)
		return False


@export
class TerminalApplication(TerminalBaseApplication):  #, ILineTerminal):
	"""
	A base-class for implementation of terminal applications emitting line-by-line messages.
	"""
	_LOG_MESSAGE_FORMAT__: ClassVar[dict[Severity, str]] = {
		Severity.Exception:            "{RED}[EXCEPTION] {message}{NOCOLOR}",
		Severity.ExceptionNote:   "{DARK_RED}            > {message}{NOCOLOR}",
		Severity.Fatal:           "{DARK_RED}[FATAL]     {message}{NOCOLOR}",
		Severity.Error:                "{RED}[ERROR]     {message}{NOCOLOR}",
		Severity.ErrorNote:       "{DARK_RED}            > {message}{NOCOLOR}",
		Severity.Quiet:              "{WHITE}{message}{NOCOLOR}",
		Severity.Critical:     "{DARK_YELLOW}[CRITICAL]  {message}{NOCOLOR}",
		Severity.CriticalNote: "{DARK_YELLOW}            > {message}{NOCOLOR}",
		Severity.Warning:           "{YELLOW}[WARNING]   {message}{NOCOLOR}",
		Severity.WarningNote:  "{DARK_YELLOW}            > {message}{NOCOLOR}",
		Severity.Info:               "{WHITE}{message}{NOCOLOR}",
		Severity.Normal:             "{WHITE}{message}{NOCOLOR}",
		Severity.DryRun:         "{DARK_CYAN}[DRY] {message}{NOCOLOR}",
		Severity.Verbose:             "{GRAY}{message}{NOCOLOR}",
		Severity.Debug:          "{DARK_GRAY}{message}{NOCOLOR}"
	}                          #: Message formatting rules.

	_LOG_LEVEL_ROUTING__: dict[Severity, tuple[tuple[Callable[[str, str], int], dict[str, str], tuple[str, ...]], ...]]  #: Message routing rules.
	_verbose:       bool        #: ``True``, if verbose messages are written.
	_debug:         bool        #: ``True``, if debug messages are written.
	_silent:        bool        #: ``True``, if no messages are written at all.
	_quiet:         bool        #: ``True``, if only errors and quiet messages are written.
	_writeLevel:    Severity    #: Minimal severity a message needs to be written.
	_writeToStdOut: bool        #: ``True``, if messages are written to ``STDOUT`` instead of ``STDERR``.

	_lines:         list[Line]  #: Every message written so far, in the order it was written.
	_baseIndent:    int         #: Indentation level added to every message's own indentation.

	_errorCount:           int  #: Number of errors written so far.
	_criticalWarningCount: int  #: Number of critical warnings written so far.
	_warningCount:         int  #: Number of warnings written so far.

	HEADLINE:       ClassVar[str]  #: Headline of the application, printed by :meth:`_PrintHeadline`.

	def __init__(self, mode: Mode = Mode.AllLinearToStdOut) -> None:
		"""
		Initializer of a line-based terminal interface.

		:param mode: Optional, defines what output (normal, error, data) to write where. Default: a linear flow all to
		             *STDOUT*.
		"""
		TerminalBaseApplication.__init__(self)
		# ILineTerminal.__init__(self, self)

		self._LOG_LEVEL_ROUTING__ = {}
		self.__InitializeLogLevelRouting(mode)

		self._verbose =        False
		self._debug =          False
		self._silent =         False
		self._quiet =          False
		self._writeLevel =     Severity.Normal
		self._writeToStdOut =  True

		self._lines =          []
		self._baseIndent =     0

		self._errorCount =           0
		self._criticalWarningCount = 0
		self._warningCount =         0

	def __InitializeLogLevelRouting(self, mode: Mode = Mode.AllLinearToStdOut) -> None:
		"""
		Expand a routing mode into a routing table containing one writing method per severity level.

		Each route holds the writing method, the colors of its stream and the message format of the severity with these
		colors filled in, split at the message. :meth:`WriteLine` joins a message with these parts, instead of formatting
		the color table into every line.

		:param mode:           Optional, routing mode to expand.
		:raises ExceptionBase: If the routing mode is not supported. |br|
		                       The note lists the modes that are supported.
		"""
		def route(
			severity: Severity,
			method:   Callable[[str, str], int],
			colors:   dict[str, str]
		) -> tuple[tuple[Callable[[str, str], int], dict[str, str], tuple[str, ...]]]:
			"""
			Nested function creating the route of a severity to a writing method with the colors of its stream.

			:param severity: The severity.
			:param method:   The method writing a line to the stream.
			:param colors:   The colors of the stream.
			:returns:        A 1-tuple consisting of the writing method, the colors of its stream and the parts of the
			                 severity's message format, which was split at the message, as a 3-tuple.
			"""
			messageFormat = self._LOG_MESSAGE_FORMAT__.get(severity, "{message}")
			parts =         tuple(messageFormat.format(message="\x00", **colors).split("\x00"))
			return ((method, colors, parts), )

		if mode is Mode.TextToStdOut_ErrorsToStdErr:
			for severity in Severity:
				if severity >= Severity.Silent and severity != Severity.Quiet:
					self._LOG_LEVEL_ROUTING__[severity] = route(severity, self.WriteLineToStdErr, self._stderrColors)
				else:
					self._LOG_LEVEL_ROUTING__[severity] = route(severity, self.WriteLineToStdOut, self._stdoutColors)
		elif mode is Mode.AllLinearToStdOut:
			for severity in Severity:
				self._LOG_LEVEL_ROUTING__[severity] =   route(severity, self.WriteLineToStdOut, self._stdoutColors)
		elif mode is Mode.DataToStdOut_OtherToStdErr:
			for severity in Severity:
				self._LOG_LEVEL_ROUTING__[severity] =   route(severity, self.WriteLineToStdErr, self._stderrColors)
		else:  # pragma: no cover
			ex = ExceptionBase(f"Unsupported mode '{mode}'.")
			ex.add_note(f"Unsupported modes '{', '.join(m.name for m in Mode)}'.")
			raise ex

	def _PrintHeadline(self, width: int = 80) -> None:
		"""
		Helper method to print the program headline.

		Each line is colored with ``HEADLINE`` of the colors of the stream normal messages are written to, and ends with
		``NOCOLOR``.

		:param width: Optional, number of characters for horizontal lines.

		.. admonition:: Generated output

		   .. code-block::

		      =========================
		          centered headline
		      =========================
		"""
		if width == 0:
			width = self._width

		_, colors, _ = self._LOG_LEVEL_ROUTING__[Severity.Normal][0]

		headline = colors["HEADLINE"]
		reset =    colors["NOCOLOR"]

		self.WriteNormal(f"{headline}{'=' * width}{reset}")
		self.WriteNormal(f"{headline}{self.HEADLINE: ^{width}s}{reset}")
		self.WriteNormal(f"{headline}{'=' * width}{reset}")

	def _PrintVersion(self, packageName: Nullable[str] = None, versionCheckTimeout: int = 1) -> None:
		"""
		Helper method to print the version information.

		The author(s), email, copyright, version and URLs are read from the dunder variables of the module the class
		constant :attr:`DUNDER_MODULE` refers to. If it is ``None``, every dunder variable counts as missing.

		:param packageName:         Optional, name of the package on PyPI. If given, the latest released version is
		                            queried and reported as an available update. Default: ``None``.
		:param versionCheckTimeout: Optional, timeout in seconds for the PyPI request. Default: ``1``.
		:raises TypeError:          If parameter 'packageName' is not of type :class:`str`. |br|
		                            A module with dunder variables is set as class constant :attr:`DUNDER_MODULE`.

		.. admonition:: Example usage

		   .. code-block:: Python

		      import myPackage

		      class Application(TerminalApplication):
		        HEADLINE =      "My Application"
		        DUNDER_MODULE = myPackage

		        def HandleVersion(self, _: Namespace) -> None:
		          self._PrintHeadline()
		          self._PrintVersion("myPackage")
		"""
		if packageName is not None and not isinstance(packageName, str):
			ex = TypeError("Parameter 'packageName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(packageName)}'.")
			if isinstance(packageName, ModuleType):
				ex.add_note("A module with dunder variables is set as class constant 'DUNDER_MODULE'.")
			raise ex

		_, colors, _ = self._LOG_LEVEL_ROUTING__[Severity.Normal][0]
		dunderModule = self.DUNDER_MODULE
		red =          colors["DARK_RED"]

		copyrights = getattr(dunderModule, "__copyright__", "{RED}Copyright not set!".format(RED=red)).split("\n", 1)
		self.WriteNormal(f"Copyright:     {copyrights[0]}")
		for copyright in copyrights[1:]:
			self.WriteNormal(f"               {copyright}")

		license = getattr(dunderModule, "__license__", "{RED}License not set!".format(RED=red))
		self.WriteNormal(f"License:       {license}")

		authors = getattr(dunderModule, "__author__", "{RED}Unknown author!".format(RED=red)).split(", ")
		self.WriteNormal(f"Authors:       {authors[0]}")
		for author in authors[1:]:
			self.WriteNormal(f"               {author}")

		if (email := getattr(dunderModule, "__email__", None)) is not None:
			self.WriteNormal(f"Email:         {email}")

		if (version := getattr(dunderModule, "__version__", None)) is None:
			self.WriteNormal("Version:       {RED}Version not set!".format(RED=red))
		else:
			currentVersion = PythonVersion.Parse(version)
			if packageName is None:
				update = ""
			elif (pypiVersion := self._GetLatestVersion(packageName, versionCheckTimeout)) is not None:
				latestVersion = PythonVersion.Parse(pypiVersion)
				update = f" (Update available: v{latestVersion})" if currentVersion < latestVersion else " (latest)"
			else:
				update = " (PyPI timeout)"
			self.WriteNormal(f"Version:       v{version}{update}")

		if (projectURL := getattr(dunderModule, "__project_url__", None)) is not None:
			self.WriteNormal(f"Project:       {projectURL}")

		if (documentationURL := getattr(dunderModule, "__documentation_url__", None)) is not None:
			self.WriteNormal(f"Documentation: {documentationURL}")

		if (issueTrackerURL := getattr(dunderModule, "__issue_tracker_url__", None)) is not None:
			self.WriteNormal(f"Issue tracker: {issueTrackerURL}")

	def _GetLatestVersion(self, packageName: str, timeout: int = 1) -> Nullable[str]:
		"""
		Query PyPI for the latest released version of a package.

		Every error - an unreachable index, a timeout, an unknown package - is answered with ``None``, because a version
		check must not fail the application it is printing the version of.

		:param packageName: Name of the package on PyPI.
		:param timeout:     Optional, timeout in seconds for the request. Default: ``1``.
		:returns:           The latest version as a string, or ``None``, if it couldn't be determined.
		"""
		from json import loads
		from urllib.request import urlopen, Request

		request = Request(
			url=f"https://pypi.org/pypi/{packageName}/json",
			headers={'User-Agent': f'{packageName}-Version-Check'}
		)
		try:
			with urlopen(request, timeout=timeout) as response:
				data: dict[str, dict[str, str]] = loads(response.read().decode())
				return data["info"]["version"]
		except Exception:
			return None

	def Configure(
		self,
		*,
		verbose: bool = False,
		debug:   bool = False,
		silent:  bool = False,
		quiet:   bool = False,
		writeToStdOut: bool = True
	) -> None:
		"""
		Configure the verbosity of the application, usually from the command line switches.

		The resulting :attr:`LogLevel` is the minimum severity a message needs to be written: ``Severity.Debug`` in debug
		mode, ``Severity.Verbose`` in verbose mode, ``Severity.Silent`` in silent mode, ``Severity.Quiet`` in quiet mode,
		otherwise ``Severity.Normal``. Debug mode implies verbose mode.

		:param verbose:       Optional, write verbose messages. Default: ``False``.
		:param debug:         Optional, write debug messages, implying verbose messages. Default: ``False``.
		:param silent:        Optional, reduce the messages to warnings and higher severities. Default: ``False``.
		:param quiet:         Optional, reduce the messages to errors and always visible messages. Default: ``False``.
		:param writeToStdOut: Optional, write to ``STDOUT``. Default: ``True``.
		"""
		self._verbose =       True if debug else verbose
		self._debug =         debug
		self._silent =        silent
		self._quiet =         quiet

		if quiet:
			self._writeLevel =  Severity.Quiet
		elif silent:
			self._writeLevel =  Severity.Silent
		elif debug:
			self._writeLevel =  Severity.Debug
		elif verbose:
			self._writeLevel =  Severity.Verbose
		else:
			self._writeLevel =  Severity.Normal

		self._writeToStdOut = writeToStdOut

	@readonly
	def Verbose(self) -> bool:
		"""
		Check if verbose messages are enabled.

		:returns: ``True``, if verbose messages are written.
		"""
		return self._verbose

	@readonly
	def Debug(self) -> bool:
		"""
		Check if debug messages are enabled.

		:returns: ``True``, if debug messages are written.
		"""
		return self._debug

	@readonly
	def Silent(self) -> bool:
		"""
		Check if silent mode is enabled.

		:returns: ``True``, if silent mode is enabled.
		"""
		return self._silent

	@readonly
	def Quiet(self) -> bool:
		"""
		Check if quiet mode is enabled.

		:returns: ``True``, if quiet mode is enabled.
		"""
		return self._quiet

	@property
	def LogLevel(self) -> Severity:
		"""
		Property to access the minimal severity level a message needs to be written (:attr:`_writeLevel`).

		Assigning a level replaces what :meth:`Configure` computed from the verbosity switches.

		:returns: The current minimal severity level.
		"""
		return self._writeLevel

	@LogLevel.setter
	def LogLevel(self, value: Severity) -> None:
		self._writeLevel = value

	@property
	def BaseIndent(self) -> int:
		"""
		Property to access the base indentation level of written messages (:attr:`_baseIndent`).

		The assigned level is added to every message's own indentation.

		:returns: Base indentation level.
		"""
		return self._baseIndent

	@BaseIndent.setter
	def BaseIndent(self, value: int) -> None:
		self._baseIndent = value

	@readonly
	def WarningCount(self) -> int:
		"""
		Read-only property to access the number of counted warnings.

		:returns: Number of warnings.
		"""
		return self._warningCount

	@readonly
	def CriticalWarningCount(self) -> int:
		"""
		Read-only property to access the number of counted critical warnings.

		:returns: Number of critical warnings.
		"""
		return self._criticalWarningCount

	@readonly
	def ErrorCount(self) -> int:
		"""
		Read-only property to access the number of counted errors.

		:returns: Number of errors.
		"""
		return self._errorCount

	@readonly
	def Lines(self) -> list[Line]:
		"""
		Read-only property to access the list of printed lines (messages).

		:returns: List of lines.
		"""
		return self._lines

	def ExitOnPreviousErrors(self) -> None:
		"""
		Exit application if errors have been printed.

		.. seealso::

		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.
		"""
		if self._errorCount > 0:
			self.WriteFatal("Too many errors in previous steps.")

	def ExitOnPreviousCriticalWarnings(
		self,
		includeErrors: bool = True
	) -> None:
		"""
		Exit application if error or critical warnings have been printed.

		.. seealso::

		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.

		:param includeErrors: Optional, if ``True``, count previous errors as well as critical warnings.
		"""
		if includeErrors and (self._errorCount > 0):
			if self._criticalWarningCount > 0:
				self.WriteFatal("Too many errors and critical warnings in previous steps.")
			else:
				self.WriteFatal("Too many errors in previous steps.")
		elif self._criticalWarningCount > 0:
			self.WriteFatal("Too many critical warnings in previous steps.")

	def ExitOnPreviousWarnings(
		self,
		includeCriticalWarnings: bool = True,
		includeErrors:           bool = True
	) -> None:
		"""
		Exit application if error or (critical) warnings have been printed.

		.. seealso::

		   :ref:`Exit codes <TERM/ExitCodes>`
		      |rarr| The exit codes of a terminal application, and the conventions behind them.

		:param includeCriticalWarnings: Optional, if ``True``, count previous critical warnings as well as warnings.
		:param includeErrors:           Optional, if ``True``, count previous errors as well.
		"""
		if includeErrors and (self._errorCount > 0):
			if includeCriticalWarnings and (self._criticalWarningCount > 0):
				if self._warningCount > 0:
					self.WriteFatal("Too many errors and (critical) warnings in previous steps.")
				else:
					self.WriteFatal("Too many errors and critical warnings in previous steps.")
			elif self._warningCount > 0:
				self.WriteFatal("Too many warnings in previous steps.")
			else:
				self.WriteFatal("Too many errors in previous steps.")
		elif includeCriticalWarnings and (self._criticalWarningCount > 0):
			if self._warningCount > 0:
				self.WriteFatal("Too many (critical) warnings in previous steps.")
			else:
				self.WriteFatal("Too many critical warnings in previous steps.")
		elif self._warningCount > 0:
			self.WriteFatal("Too many warnings in previous steps.")

	def WriteLine(self, line: Line) -> bool:
		"""
		Print a formatted line to the underlying terminal/console offered by the operating system.

		The message is indented by :attr:`INDENT` repeated :attr:`Line.Indent` times. The indentation is applied to the
		message, not to the whole line, so the severity markers stay in one column.

		:param line: Line object to indent, format and print.
		:returns:    True, if line was actually written.
		"""
		if line.Severity < self._writeLevel:
			return False

		self._lines.append(line)
		indentedMessage = self.INDENT * line.Indent + line.Message
		end =             "\n" if line.AppendLinebreak else ""
		for method, _, parts in self._LOG_LEVEL_ROUTING__[line.Severity]:
			method(indentedMessage.join(parts), end=end)

		return True

	def TryWriteLine(self, line) -> bool:
		"""
		Check if a line object of a certain severity would be written.

		:param line: Line object to check.
		:returns:    True, if line would be written.
		"""
		severity: Severity = line.Severity     # '@readonly' hands out 'Any' until it is typed - see T75
		return severity >= self._writeLevel

	def WriteFatal(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True,
		exitCode: int = 0,
		immediateExit: bool = True
	) -> bool:
		"""
		Write a fatal message and exit.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:param exitCode:        Optional, exit application with this exit code. Default: ``0`` |br|
		                        If ``0``, use :attr:`FATAL_EXIT_CODE` as exit code.
		:param immediateExit:   Optional, exit application immediately. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		ret = self.WriteLine(Line(message, Severity.Fatal, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))
		if immediateExit:
			self.FatalExit(exitCode)
		return ret

	def WriteError(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write an error message.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		self._errorCount += 1
		return self.WriteLine(Line(message, Severity.Error, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteQuiet(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write an always visible message.

		This message is even visible in quiet mode.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		return self.WriteLine(Line(message, Severity.Quiet, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteCritical(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a critical message.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		self._criticalWarningCount += 1
		return self.WriteLine(Line(message, Severity.Critical, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteErrorNote(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a note belonging to an error, which is where the advice for fixing it goes.

		Depending on internal settings and rules, a note might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the note.
		:param appendLinebreak: Optional, append a linebreak after the note. Default: ``True``
		:returns:               True, if note was actually written.
		"""
		return self.WriteLine(
			Line(message, Severity.ErrorNote, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak)
		)

	def WriteCriticalNote(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a critical note.

		Depending on internal settings and rules, a note might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the note.
		:param appendLinebreak: Optional, append a linebreak after the note. Default: ``True``
		:returns:               True, if note was actually written.
		"""
		return self.WriteLine(Line(message, Severity.CriticalNote, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteWarning(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a warning message.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		self._warningCount += 1
		return self.WriteLine(Line(message, Severity.Warning, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteWarningNote(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a warning note.

		Depending on internal settings and rules, a note might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the note.
		:param appendLinebreak: Optional, append a linebreak after the note. Default: ``True``
		:returns:               True, if note was actually written.
		"""
		return self.WriteLine(Line(message, Severity.WarningNote, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteInfo(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write an info message.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		return self.WriteLine(Line(message, Severity.Info, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteNormal(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a normal message.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		return self.WriteLine(Line(message, Severity.Normal, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteTable(self, table: Table, renderer: Nullable[TextRenderer] = None) -> None:
		"""
		Write a table as plain text, a normal message per line.

		A :class:`~pyTooling.Table.Text.TextRenderer` renders the table (see :ref:`plain-text tables
		<STRUCT/Table/Text>`), :meth:`WriteNormal` writes each line, so the base indentation, the stream and its colors
		apply. A table without columns or without rows writes nothing.

		:param table:       The table to write.
		:param renderer:    Optional, the renderer, e.g. with another separator or a header rule. Default: ``None``, a new
		                    :class:`~pyTooling.Table.Text.TextRenderer`.
		:raises ValueError: If parameter 'table' is None.
		:raises TypeError:  If parameter 'table' is not of type :class:`~pyTooling.Table.Table`.
		:raises TypeError:  If parameter 'renderer' is not of type :class:`~pyTooling.Table.Text.TextRenderer`.
		:raises TypeError:  If a value of the table has no length.
		:raises ValueError: If the text of a cell has a line break.
		"""
		from pyTooling.Table      import Table
		from pyTooling.Table.Text import TextRenderer

		if table is None:
			raise ValueError("Parameter 'table' is None.")
		elif not isinstance(table, Table):
			ex = TypeError("Parameter 'table' is not of type 'Table'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(table)}'.")
			raise ex

		if renderer is None:
			renderer = TextRenderer()
		elif not isinstance(renderer, TextRenderer):
			ex = TypeError("Parameter 'renderer' is not of type 'TextRenderer'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(renderer)}'.")
			raise ex

		for line in renderer.Render(table).splitlines():
			self.WriteNormal(line)

	def WriteVerbose(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a verbose message.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		return self.WriteLine(Line(message, Severity.Verbose, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteDebug(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a debug message.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		return self.WriteLine(Line(message, Severity.Debug, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))

	def WriteDryRun(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		"""
		Write a dry-run message message.

		Depending on internal settings and rules, a message might be skipped.

		:param message:         Message to write.
		:param indent:          Optional, indentation level of the message.
		:param appendLinebreak: Optional, append a linebreak after the message. Default: ``True``
		:returns:               True, if message was actually written.
		"""
		return self.WriteLine(Line(message, Severity.DryRun, indent=self._baseIndent + indent, appendLinebreak=appendLinebreak))


@export
class TerminalApplicationProtocol(Protocol):
	"""
	The members a mixin-class can expect from a :class:`TerminalApplication` it is mixed into.

	A mixin-class implementing command handlers writes messages, reads the verbosity and exits through its host class. It
	names this protocol as its ``expects`` class keyword argument, so a class mixing it in without being a
	:class:`TerminalApplication` can't be instantiated. Annotating ``self`` with the protocol lets a type-checker check
	the calls inside the mixin-class:

	.. code-block:: Python

	   class PipelineHandlers(metaclass=ExtendedType, mixin=True, expects=TerminalApplicationProtocol):
	     def HandlePipeline(self: TerminalApplicationProtocol, args: Namespace) -> None:
	       self._PrintHeadline()
	       self.WriteNormal("...")

	.. seealso::

	   :class:`~pyTooling.MetaClasses.ExtendedType`
	      |rarr| The ``expects`` class keyword argument of mixin-classes.
	"""

	@InheritDocString(TerminalApplication)
	def _PrintHeadline(self, width: int = 80) -> None:
		...

	@readonly
	@InheritDocString(TerminalApplication)
	def Width(self) -> int:
		...

	@readonly
	@InheritDocString(TerminalApplication)
	def Verbose(self) -> bool:
		...

	@readonly
	@InheritDocString(TerminalApplication)
	def Debug(self) -> bool:
		...

	@readonly
	@InheritDocString(TerminalApplication)
	def Quiet(self) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def Exit(self, returnCode: int = 0) -> NoReturn:
		...

	@InheritDocString(TerminalApplication)
	def ExitOnBrokenPipe(self) -> NoReturn:
		...

	@InheritDocString(TerminalApplication)
	def ExitOnPreviousErrors(self) -> None:
		...

	@InheritDocString(TerminalApplication)
	def ExitOnPreviousCriticalWarnings(
		self,
		includeErrors: bool = True
	) -> None:
		...

	@InheritDocString(TerminalApplication)
	def ExitOnPreviousWarnings(
		self,
		includeCriticalWarnings: bool = True,
		includeErrors:           bool = True
	) -> None:
		...

	@InheritDocString(TerminalApplication)
	def WriteFatal(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True,
		exitCode: int = 0,
		immediateExit: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteError(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteErrorNote(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteCritical(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteCriticalNote(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteWarning(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteWarningNote(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteInfo(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteQuiet(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteNormal(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteVerbose(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteDebug(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...

	@InheritDocString(TerminalApplication)
	def WriteDryRun(
		self,
		message: str,
		*,
		indent: int = 0,
		appendLinebreak: bool = True
	) -> bool:
		...
