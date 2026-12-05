# ==================================================================================================================== #
#             _____           _ _             _____     _     _                                                        #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _|_   _|_ _| |__ | | ___                                                   #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |/ _` | '_ \| |/ _ \                                                  #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| | (_| | |_) | |  __/                                                  #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_|\__,_|_.__/|_|\___|                                                  #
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
Unit tests for :mod:`pyTooling.Table`: walking a table with a visitor.
"""
from pyTooling.MetaClasses import AbstractClassError
from pyTooling.Table       import GroupKind, Cell, SpannedCell, Row, Column, RowGroup, ColumnGroup, Table, Visitor
from pyTooling.Testing     import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Recorder(Visitor):
	"""A visitor recording the events of a walk."""

	_events: list[str]  #: The events, as ``"<event>:<value>"``.

	def __init__(self) -> None:
		"""
		Initializes a visitor without events.
		"""
		super().__init__()

		self._events = []

	def VisitTable(self, table: Table) -> None:
		self._events.append(f"VisitTable:{table.Value}")

	def DepartTable(self, table: Table) -> None:
		self._events.append(f"DepartTable:{table.Value}")

	def VisitColumnGroup(self, columnGroup: ColumnGroup) -> None:
		self._events.append(f"VisitColumnGroup:{columnGroup.Kind.name}")

	def DepartColumnGroup(self, columnGroup: ColumnGroup) -> None:
		self._events.append(f"DepartColumnGroup:{columnGroup.Kind.name}")

	def VisitColumn(self, column: Column) -> None:
		self._events.append(f"VisitColumn:{column.ID}")

	def DepartColumn(self, column: Column) -> None:
		self._events.append(f"DepartColumn:{column.ID}")

	def VisitRowGroup(self, rowGroup: RowGroup) -> None:
		self._events.append(f"VisitRowGroup:{rowGroup.Kind.name}")

	def DepartRowGroup(self, rowGroup: RowGroup) -> None:
		self._events.append(f"DepartRowGroup:{rowGroup.Kind.name}")

	def VisitRow(self, row: Row) -> None:
		self._events.append(f"VisitRow:{row.ID}")

	def DepartRow(self, row: Row) -> None:
		self._events.append(f"DepartRow:{row.ID}")

	def VisitCell(self, cell: Cell) -> None:
		self._events.append(f"VisitCell:{cell.Value}")

	def DepartCell(self, cell: Cell) -> None:
		self._events.append(f"DepartCell:{cell.Value}")

	def VisitSpannedCell(self, cell: SpannedCell) -> None:
		self._events.append(f"VisitSpannedCell:{cell.Anchor.Value}")

	def DepartSpannedCell(self, cell: SpannedCell) -> None:
		self._events.append(f"DepartSpannedCell:{cell.Anchor.Value}")


class Walk(Testcase):
	def test_Visitor(self) -> None:
		with self.assertRaises(AbstractClassError) as context:
			_ = Visitor()
		self.assertEqual("Class 'Visitor' is abstract and needs to be derived.", str(context.exception))

	def test_EmptyTable(self) -> None:
		recorder = Recorder()
		Table(value="t").Visit(recorder)

		self.assertListEqual(["VisitTable:t", "DepartTable:t"], recorder._events)

	def test_Table(self) -> None:
		table = Table(
			value="t",
			columnGroups=(
				ColumnGroup(GroupKind.Header, (Column(columnID="a"), )),
				ColumnGroup(GroupKind.Body, (Column(columnID="b"), Column(columnID="c")))
			),
			rowGroups=(
				RowGroup(GroupKind.Header, (Row((Cell("A"), Cell("BC"), Cell()), 1), )),
				RowGroup(GroupKind.Body, (Row((Cell("a"), Cell("b"), Cell("c")), 2), ))
			)
		)
		table.Rows[0].Cells[1].ColumnSpan = 2

		recorder = Recorder()
		table.Visit(recorder)

		self.assertListEqual(
			[
				"VisitTable:t",
				"VisitColumnGroup:Header",
				"VisitColumn:a", "DepartColumn:a",
				"DepartColumnGroup:Header",
				"VisitColumnGroup:Body",
				"VisitColumn:b", "DepartColumn:b",
				"VisitColumn:c", "DepartColumn:c",
				"DepartColumnGroup:Body",
				"VisitRowGroup:Header",
				"VisitRow:1",
				"VisitCell:A", "DepartCell:A",
				"VisitCell:BC", "DepartCell:BC",
				"VisitSpannedCell:BC", "DepartSpannedCell:BC",
				"DepartRow:1",
				"DepartRowGroup:Header",
				"VisitRowGroup:Body",
				"VisitRow:2",
				"VisitCell:a", "DepartCell:a",
				"VisitCell:b", "DepartCell:b",
				"VisitCell:c", "DepartCell:c",
				"DepartRow:2",
				"DepartRowGroup:Body",
				"DepartTable:t"
			],
			recorder._events
		)

	def test_Elements(self) -> None:
		recorder = Recorder()
		row =      Row((Cell(1), ), "r")
		row.Visit(recorder)
		Column(columnID="c").Visit(recorder)

		self.assertListEqual(
			["VisitRow:r", "VisitCell:1", "DepartCell:1", "DepartRow:r", "VisitColumn:c", "DepartColumn:c"],
			recorder._events
		)
