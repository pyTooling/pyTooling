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
Unit tests for :mod:`pyTooling.TerminalUI`: a pipe closed by its reader, e.g. ``| head``.

A :class:`BrokenPipeError` raised while the application writes to ``STDOUT`` ends the application quietly with
:attr:`~pyTooling.TerminalUI.TerminalBaseApplication.BROKEN_PIPE_EXIT_CODE`.
"""
from io                   import StringIO, TextIOWrapper
from os                   import close, fstat, pipe
from os.path              import devnull, samestat
from os                   import stat
from sys                  import platform
from unittest             import skipIf
from unittest.mock        import patch

from pyTooling            import TerminalUI
from pyTooling.TerminalUI import TerminalBaseApplication, TerminalApplication, Mode
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class PipeApplication(TerminalApplication):
	"""An application writing text to STDOUT and errors to STDERR; each testcase derives its own, as it is a singleton."""

	def __init__(self) -> None:
		"""Initializes an application writing text to STDOUT and errors to STDERR."""
		super().__init__(Mode.TextToStdOut_ErrorsToStdErr)


def brokenPipe(lineBuffered: bool) -> TextIOWrapper:
	"""
	Create a text stream writing into a pipe, whose reader is closed.

	:param lineBuffered: ``True``, if each line is written at once; otherwise the stream is block-buffered.
	:returns:            The text stream.
	"""
	readEnd, writeEnd = pipe()
	close(readEnd)
	return open(writeEnd, "w", buffering=1 if lineBuffered else -1, encoding="utf-8")


def createApplication(applicationClass: type[PipeApplication], stdout: object) -> tuple[PipeApplication, StringIO]:
	"""
	Create an application writing to a given ``STDOUT`` and a text buffer as ``STDERR``.

	:param applicationClass: Application class to instantiate; each testcase declares its own, as it is a singleton.
	:param stdout:           The stream used as ``STDOUT``.
	:returns:                The application and its ``STDERR`` buffer.
	"""
	stderr = StringIO()
	with (
		patch.object(TerminalUI, "stdout", stdout),
		patch.object(TerminalUI, "stderr", stderr),
		patch.object(TerminalBaseApplication, "InitializeColors")
	):
		return applicationClass(), stderr


@skipIf(platform == "win32", "Windows reports a write into a closed pipe differently (not BrokenPipeError).")
class BrokenPipe(Testcase):
	def test_PrintException(self) -> None:
		"""A broken pipe raised while writing a line to STDOUT exits quietly with exit code 141."""
		class Application(PipeApplication):
			pass

		stdout =              brokenPipe(lineBuffered=True)
		application, stderr = createApplication(Application, stdout)

		try:
			application.WriteNormal("line 1")
		except BrokenPipeError as ex:
			error = ex  # assertRaises would strip the traceback, which PrintException reads
		else:  # pragma: no cover
			self.fail("Writing into a closed pipe raised no BrokenPipeError.")

		with self.assertRaises(SystemExit) as context:
			application.PrintException(error)

		self.assertEqual(TerminalBaseApplication.BROKEN_PIPE_EXIT_CODE, context.exception.code)
		self.assertEqual(141, context.exception.code)
		self.assertEqual("", stderr.getvalue())
		self.assertTrue(samestat(fstat(stdout.fileno()), stat(devnull)))
		stdout.close()

	def test_Exit(self) -> None:
		"""Output left in STDOUT's buffer fails at the exit: the application exits quietly with exit code 141."""
		class Application(PipeApplication):
			pass

		stdout =              brokenPipe(lineBuffered=False)
		application, stderr = createApplication(Application, stdout)
		application.WriteNormal("line 1")

		with self.assertRaises(SystemExit) as context:
			application.Exit()

		self.assertEqual(141, context.exception.code)
		self.assertEqual("", stderr.getvalue())
		stdout.close()

	def test_ExitOnBrokenPipe(self) -> None:
		"""A topmost exception handler calls ExitOnBrokenPipe; STDOUT is the null device afterwards."""
		class Application(PipeApplication):
			pass

		stdout =              brokenPipe(lineBuffered=False)
		application, stderr = createApplication(Application, stdout)
		application.WriteNormal("line 1")

		with self.assertRaises(SystemExit) as context:
			application.ExitOnBrokenPipe()

		self.assertEqual(141, context.exception.code)
		self.assertEqual("", stderr.getvalue())
		self.assertTrue(samestat(fstat(stdout.fileno()), stat(devnull)))
		stdout.write("line 2\n")
		stdout.close()


class OtherBrokenPipe(Testcase):
	def test_PrintException(self) -> None:
		"""A broken pipe not raised while writing to STDOUT, e.g. to a subprocess, is printed as any exception."""
		class Application(PipeApplication):
			pass

		application, stderr = createApplication(Application, StringIO())

		def writeToSubprocess() -> None:
			raise BrokenPipeError(32, "Broken pipe")

		try:
			writeToSubprocess()
		except BrokenPipeError as ex:
			error = ex  # assertRaises would strip the traceback, which PrintException reads

		with self.assertRaises(SystemExit) as context:
			application.PrintException(error)

		self.assertEqual(TerminalBaseApplication.UNHANDLED_EXCEPTION_EXIT_CODE, context.exception.code)
		self.assertIn("BrokenPipeError", stderr.getvalue())

	def test_NoFileDescriptor(self) -> None:
		"""A STDOUT without file descriptor, e.g. a text buffer, isn't redirected."""
		class Application(PipeApplication):
			pass

		application, stderr = createApplication(Application, StringIO())

		with self.assertRaises(SystemExit) as context:
			application.ExitOnBrokenPipe()

		self.assertEqual(141, context.exception.code)
		self.assertEqual("", stderr.getvalue())
