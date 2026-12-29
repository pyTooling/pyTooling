# ==================================================================================================================== #
#             _____           _ _               ____           _            _             ____  ____                   #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|__ _ _ __| |_ ___  ___(_) __ _ _ __ |___ \|  _ \                  #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |   / _` | '__| __/ _ \/ __| |/ _` | '_ \  __) | | | |                 #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |__| (_| | |  | ||  __/\__ \ | (_| | | | |/ __/| |_| |                 #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____\__,_|_|   \__\___||___/_|\__,_|_| |_|_____|____/                  #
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
Unit tests for :mod:`pyTooling.Cartesian2D.Components.Structure`.
"""
from pyTooling.Cartesian2D                      import AlreadyOwnedError, Offset2D, Point2D
from pyTooling.Cartesian2D.Drawing              import Circle, CurrentColor, Stroke, TextAlignment
from pyTooling.Cartesian2D.Groups               import EmptyGroupError, Group2D
from pyTooling.Cartesian2D.Components.Structure import Cell, Compartment, ElementCell, Member, Row, TextCell
from pyTooling.Cartesian2D.Components.Style     import TextStyle
from pyTooling.MetaClasses                      import AbstractClassError
from pyTooling.Testing                          import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


CIRCLE = Circle(Point2D(5, 5), 5, stroke=Stroke(2, CurrentColor()))


class Cells(Testcase):
	def test_AbstractClass(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Cell()

	def test_TextCell(self) -> None:
		cell = TextCell("next")

		self.assertEqual("next", cell.Text)
		self.assertIsNone(cell.Style)
		self.assertIs(TextAlignment.Left, cell.Alignment)

	def test_TextCell_Style(self) -> None:
		style = TextStyle()
		cell =  TextCell("next", style, alignment=TextAlignment.Right)

		self.assertIs(style, cell.Style)
		self.assertIs(TextAlignment.Right, cell.Alignment)

	def test_TextCell_Parameters(self) -> None:
		for parameters, exceptionType, message in (
			({"text": None},                   ValueError, "Parameter 'text' is None."),
			({"text": 1},                      TypeError,  "Parameter 'text' is not of type 'str'."),
			({"text": ""},                     ValueError, "Parameter 'text' is empty."),
			({"text": "a", "style": 1},        TypeError,  "Parameter 'style' is not of type 'TextStyle'."),
			({"text": "a", "alignment": None}, ValueError, "Parameter 'alignment' is None."),
			({"text": "a", "alignment": 1},    TypeError,  "Parameter 'alignment' is not of type 'TextAlignment'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = TextCell(**parameters)

				self.assertEqual(message, str(context.exception))

	def test_ElementCell(self) -> None:
		"""The cell holds a copy, so changing the element doesn't change the cell."""
		circle = Circle(Point2D(5, 5), 5)
		cell =   ElementCell(circle, alignment=TextAlignment.Center)

		circle.Move(Offset2D(1, 1))

		self.assertIsNone(circle.Parent)
		self.assertIs(TextAlignment.Center, cell.Alignment)
		self.assertIsInstance(cell.Element, Circle)
		self.assertIsNot(circle, cell.Element)
		self.assertIsNone(cell.Element.Parent)
		self.assertEqual(5, cell.Element.Center.X)

	def test_ElementCell_Parameters(self) -> None:
		for element, exceptionType, message in (
			(None,      ValueError,      "Parameter 'element' is None."),
			("circle",  TypeError,       "Parameter 'element' is not of type 'Element2D'."),
			(Group2D(), EmptyGroupError, "Group2D has no children.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = ElementCell(element)

				self.assertEqual(message, str(context.exception))


class Rows(Testcase):
	def test_Defaults(self) -> None:
		row = Row(())

		self.assertTupleEqual((), row.Cells)
		self.assertIsNone(row.ID)
		self.assertTupleEqual((), row.Rows)
		self.assertFalse(row.IsSection)
		self.assertIsNone(row.Style)
		self.assertIsNone(row.Parent)

	def test_Properties(self) -> None:
		cells = (TextCell("a"), None, ElementCell(CIRCLE))
		style = TextStyle()
		row =   Row(iter(cells), rowID=("a", 1), isSection=True, style=style)

		self.assertTupleEqual(cells, row.Cells)
		self.assertTupleEqual(("a", 1), row.ID)
		self.assertTrue(row.IsSection)
		self.assertIs(style, row.Style)

	def test_Nested(self) -> None:
		inner =  Member("c")
		middle = Member("b", rows=(inner, ))
		outer =  Member("a", rows=(middle, ))
		last =   Member("d", parent=outer)

		self.assertTupleEqual((middle, last), outer.Rows)
		self.assertListEqual([middle, inner, last], list(outer.IterateRows()))
		self.assertIs(outer, middle.Parent)
		self.assertIs(middle, inner.Parent)
		self.assertIs(outer, last.Parent)

	def test_Parameters(self) -> None:
		for parameters, exceptionType, message in (
			({"cells": None},                  ValueError, "Parameter 'cells' is None."),
			({"cells": 1},                     TypeError,  "Parameter 'cells' is not iterable."),
			({"cells": ("a", )},               TypeError,  "An element of parameter 'cells' is not of type 'Cell'."),
			({"cells": (), "rowID": []},       TypeError,  "Parameter 'rowID' is not hashable."),
			({"cells": (), "rows": 1},         TypeError,  "Parameter 'rows' is not iterable."),
			({"cells": (), "rows": (None, )},  ValueError, "An element of parameter 'rows' is None."),
			({"cells": (), "rows": ("a", )},   TypeError,  "An element of parameter 'rows' is not of type 'Row'."),
			({"cells": (), "isSection": None}, ValueError, "Parameter 'isSection' is None."),
			({"cells": (), "isSection": 1},    TypeError,  "Parameter 'isSection' is not of type 'bool'."),
			({"cells": (), "style": 1},        TypeError,  "Parameter 'style' is not of type 'TextStyle'."),
			({"cells": (), "parent": 1},       TypeError,  "Parameter 'parent' is not of type 'Compartment' or 'Row'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = Row(**parameters)

				self.assertEqual(message, str(context.exception))

	def test_AlreadyOwned(self) -> None:
		row = Member("a", parent=Compartment())

		with self.assertRaises(AlreadyOwnedError) as context:
			_ = Compartment(rows=(row, ))

		self.assertEqual("Row is owned by a compartment or row already.", str(context.exception))

		row = Member("b")
		with self.assertRaises(AlreadyOwnedError):
			_ = Compartment(rows=(row, row))


class Members(Testcase):
	def test_Cells(self) -> None:
		name, typeName, value, multiplicity = Member("next", "Node*", "0x10", "0..1").Cells

		self.assertEqual("next", name.Text)
		self.assertEqual("Node*", typeName.Text)
		self.assertEqual("0x10", value.Text)
		self.assertEqual("0..1", multiplicity.Text)
		self.assertIs(TextAlignment.Left, value.Alignment)
		self.assertIs(TextAlignment.Right, multiplicity.Alignment)

	def test_Cells_Empty(self) -> None:
		member = Member("next", value="0x10")

		self.assertIsNone(member.Cells[1])
		self.assertEqual("0x10", member.Cells[2].Text)
		self.assertIsNone(member.Cells[3])

	def test_Properties(self) -> None:
		style =  TextStyle()
		nested = Member("b")
		member = Member("a", rowID=5, rows=(nested, ), isSection=True, style=style)

		self.assertEqual(5, member.ID)
		self.assertTupleEqual((nested, ), member.Rows)
		self.assertTrue(member.IsSection)
		self.assertIs(style, member.Style)

	def test_Parameters(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Member(None)

		self.assertEqual("Parameter 'name' is None.", str(context.exception))

		for name in ("name", "typeName", "value", "multiplicity"):
			with self.subTest(name=name):
				with self.assertRaises(TypeError) as context:
					_ = Member(**{"name": "a", name: 1})

				self.assertEqual(f"Parameter '{name}' is not of type 'str'.", str(context.exception))

				with self.assertRaises(ValueError) as context:
					_ = Member(**{"name": "a", name: ""})

				self.assertEqual(f"Parameter '{name}' is empty.", str(context.exception))


class Compartments(Testcase):
	def test_Defaults(self) -> None:
		compartment = Compartment()

		self.assertIsNone(compartment.Headline)
		self.assertTupleEqual((), compartment.Rows)
		self.assertIsNone(compartment.Parent)

	def test_Parameters(self) -> None:
		for parameters, exceptionType, message in (
			({"headline": 1},      TypeError,  "Parameter 'headline' is not of type 'str'."),
			({"headline": ""},     ValueError, "Parameter 'headline' is empty."),
			({"rows": 1},          TypeError,  "Parameter 'rows' is not iterable.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = Compartment(**parameters)

				self.assertEqual(message, str(context.exception))


def _Box(*rows: Row, style: Nullable[StructureStyle] = None) -> StructureBox:
	"""A box with a short name and one compartment."""
	return StructureBox("Box", compartments=(Compartment(rows=rows), ), style=style)
