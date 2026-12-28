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
"""Unit tests for the reports of exceptions, which reached the topmost exception handler of a terminal application."""
from argparse             import ArgumentError
from io                   import StringIO
from threading            import Thread

from pyTooling.Exceptions import ExceptionBase, MissingDependencyError
from pyTooling.TerminalUI import TerminalApplication
from pyTooling.Warning    import SupervisedThreadError
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def failingParser() -> None:
	"""A function raising the exception, whose traceback the report must show."""
	ex = ValueError("Expected 'Starting' at line 26.")
	ex.add_note("Got 'something else'.")
	raise ex


def raisedInThread() -> Exception:
	"""Run :func:`failingParser` in a thread and re-raise its exception like a thread supervisor does."""
	caught = []

	def run() -> None:
		try:
			failingParser()
		except ValueError as ex:
			caught.append(ex)

	thread = Thread(target=run, name="Classifier")
	thread.start()
	thread.join()

	try:
		raise SupervisedThreadError("Thread 'Classifier' failed.", threadName="Classifier") from caught[0]
	except SupervisedThreadError as ex:
		return ex


class ExceptionReports(Testcase):
	"""Both printers report the exception, its cause, their notes and both tracebacks."""

	@staticmethod
	def _Print(method: str, ex: Exception) -> str:
		class Application(TerminalApplication):    # own class per test: the base class is a singleton
			pass

		application =         Application()
		application._stderr = StringIO()
		try:
			getattr(application, method)(ex)
		except SystemExit:
			pass

		return application._stderr.getvalue()

	def test_SupervisedThreadError(self) -> None:
		"""The cause raised in the thread: its message, notes, location and traceback."""
		for method in ("PrintException", "PrintExceptionBase"):
			with self.subTest(method=method):
				output = self._Print(method, raisedInThread())

				self.assertIn("Exception message:    Thread 'Classifier' failed.", output)
				self.assertIn("Caused by message:  Expected 'Starting' at line 26.", output)
				self.assertIn("Notes:              Got 'something else'.", output)
				self.assertIn("Caused in:          failingParser(...) in file", output)
				self.assertIn("Traceback of the cause:", output)
				self.assertIn("in failingParser", output.split("Traceback of the cause:")[1])

	def test_Notes(self) -> None:
		"""A known exception's own notes are reported, too."""
		ex = ExceptionBase("Known.")
		ex.add_note("First note.")
		ex.add_note("Second note.")
		try:
			raise ex
		except ExceptionBase as caught:
			output = self._Print("PrintExceptionBase", caught)

		self.assertIn("Notes:                First note.", output)
		self.assertIn("                      Second note.", output)

	def test_Braces(self) -> None:
		"""Braces in the messages and notes of an exception and its cause are printed as they are."""
		for method, exceptionType in (
			("PrintException",           ValueError),
			("PrintExceptionBase",       ExceptionBase),
			("PrintNotImplementedError", NotImplementedError)
		):
			with self.subTest(method=method):
				cause = KeyError("{cause}")
				cause.add_note("Known keys: {'a': 1}.")
				cause.add_note("Unknown key: {}.")
				ex = exceptionType("Invalid choice (choose from {help,version}).")
				ex.add_note("Got value '{RED}'.")
				ex.add_note("A single brace: {")
				try:
					raise ex from cause
				except exceptionType as caught:
					output = self._Print(method, caught)

				self.assertIn("Exception message:    Invalid choice (choose from {help,version}).", output)
				self.assertIn("Notes:                Got value '{RED}'.", output)
				self.assertIn("                      A single brace: {", output)
				if method != "PrintNotImplementedError":
					self.assertIn("Caused by message:  '{cause}'", output)
					self.assertIn("Notes:              Known keys: {'a': 1}.", output)
					self.assertIn("                    Unknown key: {}.", output)

	def test_ArgumentError(self) -> None:
		"""A wrong command line is no bug: it's printed with the usage, without traceback, and exits with 2."""
		ex = ArgumentError(None, "invalid choice: '{x}'")
		ex.add_note("usage: program [-h]\n               {add,remove} ...")
		for method in ("PrintException", "PrintArgumentError"):
			with self.subTest(method=method):
				class Application(TerminalApplication):
					pass

				application =         Application()
				application._stderr = StringIO()
				with self.assertRaises(SystemExit) as context:
					getattr(application, method)(ex)

				self.assertEqual(2, context.exception.code)
				self.assertEqual(
					"[ERROR] invalid choice: '{x}'\n"
					"  usage: program [-h]\n"
					"                 {add,remove} ...\n",
					application._stderr.getvalue()
				)

	def test_Braces_MissingDependencyError(self) -> None:
		"""Braces in the message of the cause are printed as they are."""
		try:
			raise MissingDependencyError(dependency="colorama", extra="terminal") from ImportError("No module '{name}'.")
		except MissingDependencyError as caught:
			output = self._Print("PrintMissingDependencyError", caught)

		self.assertIn("Caused by:            No module '{name}'.", output)

	def test_CauseWithoutTraceback(self) -> None:
		"""A cause, which was never raised, has neither a location nor a traceback."""
		try:
			raise ExceptionBase("Known.") from FileNotFoundError("File doesn't exist.")
		except ExceptionBase as caught:
			output = self._Print("PrintExceptionBase", caught)

		self.assertIn("Caused by message:  File doesn't exist.", output)
		self.assertEqual(1, output.count("Caused in:"))
		self.assertNotIn("Traceback of the cause:", output)

	def test_NoTrailingWhitespace(self) -> None:
		"""No line of a report ends with whitespace (the known exception's report ended lines with tabs)."""
		for method in ("PrintException", "PrintExceptionBase"):
			with self.subTest(method=method):
				output = self._Print(method, raisedInThread())

				for line in output.splitlines():
					self.assertEqual(line.rstrip(), line)
