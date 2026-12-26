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
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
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
Unit tests for the colors of :mod:`pyTooling.TerminalUI`.

Messages are colored per stream, if the stream is a terminal. The environment variables ``NO_COLOR`` and
``FORCE_COLOR`` switch colors off or on for both streams.
"""
from io                   import StringIO
from os                   import environ
from typing               import TypeVar
from unittest.mock        import patch

from pyTooling.Exceptions import ExceptionBase, MissingDependencyError
from pyTooling            import TerminalUI
from pyTooling.TerminalUI import TerminalBaseApplication, TerminalApplication, Mode, Severity
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


ESCAPE =    "\x1b["                                                #: Start of an ANSI escape sequence.
UNCOLORED = dict.fromkeys(TerminalBaseApplication.FOREGROUND, "")  #: Palette of a stream without colors.

A = TypeVar("A", bound=TerminalBaseApplication)


class Stream(StringIO):
	"""A text buffer reporting whether it is a terminal."""

	_isTerminal: bool  #: ``True``, if the buffer reports to be a terminal.

	def __init__(self, isTerminal: bool) -> None:
		"""
		Initializes a text buffer reporting whether it is a terminal.

		:param isTerminal: ``True``, if :meth:`isatty` returns ``True``.
		"""
		super().__init__()
		self._isTerminal = isTerminal

	def isatty(self) -> bool:
		"""
		Report whether the buffer is a terminal.

		:returns: ``True``, if the buffer reports to be a terminal.
		"""
		return self._isTerminal


def createApplication(
	applicationClass: type[A],
	stdoutIsTerminal: bool,
	stderrIsTerminal: bool,
	noColor: str = "",
	forceColor: str = ""
) -> A:
	"""
	Create an application writing to two text buffers, which report whether they are a terminal.

	:param applicationClass: Application class to instantiate; each testcase declares its own, as it is a singleton.
	:param stdoutIsTerminal: ``True``, if ``STDOUT`` reports to be a terminal.
	:param stderrIsTerminal: ``True``, if ``STDERR`` reports to be a terminal.
	:param noColor:          Optional, value of the environment variable ``NO_COLOR``. Default: ``""``.
	:param forceColor:       Optional, value of the environment variable ``FORCE_COLOR``. Default: ``""``.
	:returns:                The application.
	"""
	with (
		patch.dict(environ, {"NO_COLOR": noColor, "FORCE_COLOR": forceColor}),
		patch.object(TerminalUI, "stdout", Stream(stdoutIsTerminal)),
		patch.object(TerminalUI, "stderr", Stream(stderrIsTerminal)),
		patch.object(TerminalBaseApplication, "InitializeColors")
	):
		return applicationClass()


class Streams(Testcase):
	def test_NoTerminal(self) -> None:
		class Application(TerminalBaseApplication):
			pass

		application = createApplication(Application, False, False)

		self.assertEqual(UNCOLORED, application.StdOutColors)
		self.assertEqual(UNCOLORED, application.StdErrColors)

	def test_NoForeground(self) -> None:
		"""``colorama``'s class isn't an attribute of the application's class."""
		self.assertFalse(hasattr(TerminalBaseApplication, "Foreground"))

	def test_Terminal(self) -> None:
		class Application(TerminalBaseApplication):
			pass

		application = createApplication(Application, True, True)

		self.assertEqual(TerminalBaseApplication.FOREGROUND, application.StdOutColors)
		self.assertEqual(TerminalBaseApplication.FOREGROUND, application.StdErrColors)

	def test_StdOutTerminal(self) -> None:
		class Application(TerminalBaseApplication):
			pass

		application = createApplication(Application, True, False)

		self.assertEqual(TerminalBaseApplication.FOREGROUND, application.StdOutColors)
		self.assertEqual(UNCOLORED, application.StdErrColors)

	def test_StdErrTerminal(self) -> None:
		class Application(TerminalBaseApplication):
			pass

		application = createApplication(Application, False, True)

		self.assertEqual(UNCOLORED, application.StdOutColors)
		self.assertEqual(TerminalBaseApplication.FOREGROUND, application.StdErrColors)

	def test_DerivedPalette(self) -> None:
		"""A derived class' palette is used."""
		palette =             dict(TerminalBaseApplication.FOREGROUND)
		palette["HEADLINE"] = "<HEADLINE>"

		class Application(TerminalBaseApplication):
			FOREGROUND = palette

		application = createApplication(Application, True, False)

		self.assertEqual(palette, application.StdOutColors)
		self.assertEqual(dict.fromkeys(palette, ""), application.StdErrColors)


class Environment(Testcase):
	def test_NoColor(self) -> None:
		class Application(TerminalBaseApplication):
			pass

		application = createApplication(Application, True, True, noColor="1")

		self.assertEqual(UNCOLORED, application.StdOutColors)
		self.assertEqual(UNCOLORED, application.StdErrColors)

	def test_ForceColor(self) -> None:
		class Application(TerminalBaseApplication):
			pass

		application = createApplication(Application, False, False, forceColor="1")

		self.assertEqual(TerminalBaseApplication.FOREGROUND, application.StdOutColors)
		self.assertEqual(TerminalBaseApplication.FOREGROUND, application.StdErrColors)

	def test_NoColor_ForceColor(self) -> None:
		"""``NO_COLOR`` is checked first."""
		class Application(TerminalBaseApplication):
			pass

		application = createApplication(Application, True, True, noColor="1", forceColor="1")

		self.assertEqual(UNCOLORED, application.StdOutColors)
		self.assertEqual(UNCOLORED, application.StdErrColors)


class Messages(Testcase):
	def test_NoTerminal(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, False, False)
		application.WriteNormal("Normal message.")
		application.WriteError("Error message.")

		self.assertEqual("Normal message.\n[ERROR]     Error message.\n", application._stdout.getvalue())

	def test_PerStream(self) -> None:
		"""Messages to ``STDOUT`` are colored, messages to the redirected ``STDERR`` aren't."""
		class Application(TerminalApplication):
			def __init__(self) -> None:
				super().__init__(mode=Mode.TextToStdOut_ErrorsToStdErr)

		application = createApplication(Application, True, False)
		application.WriteNormal("Normal message.")
		application.WriteError("Error message.")

		white =   TerminalApplication.FOREGROUND["WHITE"]
		noColor = TerminalApplication.FOREGROUND["NOCOLOR"]
		self.assertEqual(f"{white}Normal message.{noColor}\n", application._stdout.getvalue())
		self.assertEqual("[ERROR]     Error message.\n", application._stderr.getvalue())

	def test_DerivedFormat(self) -> None:
		"""A derived class' message formats are used; the colors are filled in once per route."""
		class Application(TerminalApplication):
			_LOG_MESSAGE_FORMAT__ =                 TerminalApplication._LOG_MESSAGE_FORMAT__.copy()
			_LOG_MESSAGE_FORMAT__[Severity.Error] = "{RED}error: {message} (see log){NOCOLOR}"

		application = createApplication(Application, True, True)
		application.WriteError("Error message.")

		red =     TerminalApplication.FOREGROUND["RED"]
		noColor = TerminalApplication.FOREGROUND["NOCOLOR"]
		self.assertEqual(f"{red}error: Error message. (see log){noColor}\n", application._stdout.getvalue())

	def test_Braces(self) -> None:
		"""Braces in a message are written as they are, not interpreted as format fields."""
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, False, False)
		application.WriteNormal("Set {name} to {{value}}.")

		self.assertEqual("Set {name} to {{value}}.\n", application._stdout.getvalue())

	def test_Headline_NoTerminal(self) -> None:
		class Application(TerminalApplication):
			HEADLINE = "Demo"

		application = createApplication(Application, False, False)
		application._PrintHeadline(10)

		self.assertEqual("==========\n   Demo   \n==========\n", application._stdout.getvalue())

	def test_Headline_Terminal(self) -> None:
		"""Each line is colored by the derived class' palette and ends with ``NOCOLOR``."""
		palette =             dict(TerminalApplication.FOREGROUND)
		palette["HEADLINE"] = "<HEADLINE>"
		palette["WHITE"] =    "<WHITE>"
		palette["NOCOLOR"] =  "<NOCOLOR>"

		class Application(TerminalApplication):
			FOREGROUND = palette
			HEADLINE =   "Demo"

		application = createApplication(Application, True, True)
		application._PrintHeadline(10)

		self.assertEqual(
			"<WHITE><HEADLINE>==========<NOCOLOR><NOCOLOR>\n"
			"<WHITE><HEADLINE>   Demo   <NOCOLOR><NOCOLOR>\n"
			"<WHITE><HEADLINE>==========<NOCOLOR><NOCOLOR>\n",
			application._stdout.getvalue()
		)

	def test_Version_NoTerminal(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, False, False)
		application._PrintVersion()

		self.assertNotIn(ESCAPE, application._stdout.getvalue())
		self.assertEqual("Copyright:     Copyright not set!", application.Lines[0].Message)


class ExceptionPrinters(Testcase):
	@staticmethod
	def _Raised(ex: Exception) -> Exception:
		"""
		Raise and catch an exception, so it carries the traceback every printer walks.

		:param ex: The exception to raise.
		:returns:  The same exception, with a traceback.
		"""
		try:
			raise ex
		except Exception as caught:
			return caught

	def test_PrintException_NoTerminal(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, True, False)
		with self.assertRaises(SystemExit):
			application.PrintException(self._Raised(ValueError("Something failed.")))

		output = application._stderr.getvalue()
		self.assertTrue(output.startswith("[FATAL] An unknown or unhandled exception reached"))
		self.assertNotIn(ESCAPE, output)

	def test_PrintException_Terminal(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, False, True)
		with self.assertRaises(SystemExit):
			application.PrintException(self._Raised(ValueError("Something failed.")))

		self.assertTrue(application._stderr.getvalue().startswith(TerminalApplication.FOREGROUND["RED"]))

	def test_PrintExceptionBase_NoTerminal(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, True, False)
		with self.assertRaises(SystemExit):
			application.PrintExceptionBase(self._Raised(ExceptionBase("Known.")))

		self.assertNotIn(ESCAPE, application._stderr.getvalue())

	def test_PrintNotImplementedError_NoTerminal(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, True, False)
		with self.assertRaises(SystemExit):
			application.PrintNotImplementedError(self._Raised(NotImplementedError("Not yet.")))

		self.assertNotIn(ESCAPE, application._stderr.getvalue())

	def test_PrintMissingDependencyError_NoTerminal(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, True, False)
		with self.assertRaises(SystemExit):
			application.PrintMissingDependencyError(MissingDependencyError(dependency="colorama", extra="terminal"))

		self.assertNotIn(ESCAPE, application._stderr.getvalue())
