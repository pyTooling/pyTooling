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
Unit tests for :mod:`pyTooling.TerminalUI`: the encoding of ``STDOUT`` and ``STDERR``.

A stream, which is no terminal (a pipe or a file), writes UTF-8, whatever the locale's encoding is.
"""
from io                   import StringIO, TextIOWrapper
from os                   import close, pipe, read
from unittest.mock        import patch

from pyTooling            import TerminalUI
from pyTooling.TerminalUI import TerminalApplication, Mode
from pyTooling.Testing    import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class EncodingApplication(TerminalApplication):
	"""An application writing text to STDOUT and errors to STDERR; each testcase derives its own, as it is a singleton."""

	def __init__(self) -> None:
		"""Initializes an application writing text to STDOUT and errors to STDERR."""
		super().__init__(Mode.TextToStdOut_ErrorsToStdErr)


def cp1252Pipe() -> tuple[int, TextIOWrapper]:
	"""
	Create a text stream writing into a pipe in code page 1252, the locale's encoding of a Windows pipe.

	:returns: The pipe's read end and the text stream.
	"""
	readEnd, writeEnd = pipe()
	return readEnd, open(writeEnd, "w", encoding="cp1252")


def readAll(readEnd: int) -> bytes:
	"""
	Read a pipe until its write end is closed.

	:param readEnd: The pipe's read end.
	:returns:       The bytes written into the pipe.
	"""
	content = b""
	while (chunk := read(readEnd, 4096)) != b"":
		content += chunk

	close(readEnd)
	return content


class Encoding(Testcase):
	def test_Pipes(self) -> None:
		"""STDOUT and STDERR writing into pipes are reconfigured to UTF-8: a character outside cp1252 is written."""
		class Application(EncodingApplication):
			pass

		stdoutReadEnd, stdout = cp1252Pipe()
		stderrReadEnd, stderr = cp1252Pipe()
		with patch.object(TerminalUI, "stdout", stdout), patch.object(TerminalUI, "stderr", stderr):
			application = Application()

		application.WriteNormal("normal \u2796")
		application.WriteError("error \u2796")
		stdout.close()
		stderr.close()

		self.assertEqual("utf-8", stdout.encoding)
		self.assertEqual("utf-8", stderr.encoding)
		self.assertIn("normal \u2796", readAll(stdoutReadEnd).decode("utf-8"))
		self.assertIn("error \u2796", readAll(stderrReadEnd).decode("utf-8"))

	def test_TextBuffers(self) -> None:
		"""STDOUT and STDERR, which aren't text streams of a file descriptor, e.g. text buffers, are kept as they are."""
		class Application(EncodingApplication):
			pass

		stdout = StringIO()
		stderr = StringIO()
		with patch.object(TerminalUI, "stdout", stdout), patch.object(TerminalUI, "stderr", stderr):
			application = Application()

		application.WriteNormal("normal \u2796")
		application.WriteError("error \u2796")

		self.assertIn("normal \u2796", stdout.getvalue())
		self.assertIn("error \u2796", stderr.getvalue())
