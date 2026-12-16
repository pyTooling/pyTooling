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
Unit tests for :mod:`pyTooling.Table`.

The construction of cells, rows, columns and groups is tested in :mod:`tests.unit.Table.Elements`, the construction of a
table and adding groups in :mod:`tests.unit.Table.Table`, adding and inserting rows and columns in
:mod:`tests.unit.Table.Insert`, removing and deleting them in :mod:`tests.unit.Table.Remove`, spanning cells in
:mod:`tests.unit.Table.Spans`, the visitor and the renderers in :mod:`tests.unit.Table.Visitor`,
:mod:`tests.unit.Table.Markdown` and :mod:`tests.unit.Table.ReST`, the alignment of cells in
:mod:`tests.unit.Table.Alignment`, and the CSV and JSON formats in :mod:`tests.unit.Table.CSV`
and :mod:`tests.unit.Table.JSON`.

The helper functions return the values of a table's cells.
"""
from pyTooling.Table import Table


def rowValues(table: Table) -> list[list]:
	"""
	Return the values of a table's cells, row by row.

	:param table: The table.
	:returns:     A list per row, holding the values of its cells.
	"""
	return [[cell.Value for cell in row.Cells] for row in table.Rows]


def columnValues(table: Table) -> list[list]:
	"""
	Return the values of a table's cells, column by column.

	:param table: The table.
	:returns:     A list per column, holding the values of its cells.
	"""
	return [[cell.Value for cell in column.Cells] for column in table.Columns]
