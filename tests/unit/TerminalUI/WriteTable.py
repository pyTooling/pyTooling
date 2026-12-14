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
Unit tests for :meth:`pyTooling.TerminalUI.TerminalApplication.WriteTable`: writing a :class:`~pyTooling.Table.Table`
as plain text.
"""
from pyTooling.Table              import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table
from pyTooling.Table.Text         import TextRenderer
from pyTooling.TerminalUI         import TerminalApplication
from pyTooling.Testing            import Testcase

from tests.unit.TerminalUI.Colors import createApplication


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def createTable() -> Table:
	"""
	Create the table of issue #768: an ID, a priority and a title column, a header row and two body rows.

	:returns: The table.
	"""
	return Table(
		columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column())), ),
		rowGroups=(
			RowGroup(GroupKind.Header, (Row((Cell("ID"), Cell("PRIORITY"), Cell("TITLE"))), )),
			RowGroup(GroupKind.Body, (
				Row((Cell("VM1"), Cell("high"), Cell("Name resolution ignores context items"))),
				Row((Cell("VM2"), Cell("low"), Cell("Typo")))
			))
		)
	)


class WriteTable(Testcase):
	def test_NoTerminal(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, False, False)
		application.WriteTable(createTable())

		self.assertEqual(
			"ID   PRIORITY  TITLE\n"
			"----------------------------------------------------\n"
			"VM1  high      Name resolution ignores context items\n"
			"VM2  low       Typo\n",
			application._stdout.getvalue()
		)

	def test_Colors(self) -> None:
		"""Each line is a normal message: colored on a terminal."""
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, True, True)
		application.WriteTable(createTable())

		white =   TerminalApplication.FOREGROUND["WHITE"]
		noColor = TerminalApplication.FOREGROUND["NOCOLOR"]
		self.assertEqual(f"{white}ID   PRIORITY  TITLE{noColor}\n", application._stdout.getvalue().split("\n")[0] + "\n")

	def test_Indentation(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, False, False)
		application.BaseIndent = 1
		application.WriteTable(createTable(), TextRenderer(" | ", "-"))

		self.assertEqual(
			"  ID  | PRIORITY | TITLE\n  ------------------------------------------------------\n",
			"".join(application._stdout.getvalue().splitlines(keepends=True)[:2])
		)

	def test_Empty(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, False, False)
		application.WriteTable(Table())

		self.assertEqual("", application._stdout.getvalue())

	def test_Checks(self) -> None:
		class Application(TerminalApplication):
			pass

		application = createApplication(Application, False, False)

		with self.assertRaises(ValueError) as context:
			application.WriteTable(None)
		self.assertEqual("Parameter 'table' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			application.WriteTable(Row())
		self.assertEqual("Parameter 'table' is not of type 'Table'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			application.WriteTable(createTable(), " | ")
		self.assertEqual("Parameter 'renderer' is not of type 'TextRenderer'.", str(context.exception))
