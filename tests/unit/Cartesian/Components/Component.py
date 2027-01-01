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
Unit tests for :mod:`pyTooling.Cartesian2D.Components`.
"""
from __future__                       import annotations

from pyTooling.Cartesian2D            import Element2D, Offset2D, Point2D, Size2D
from pyTooling.Cartesian2D.Components import Component
from pyTooling.Cartesian2D.Drawing    import Circle
from pyTooling.MetaClasses            import AbstractClassError
from pyTooling.Testing                import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Disk(Component):
	"""A component drawing a circle, which counts how often it's arranged."""

	_radius:       float  #: Radius of the circle.
	_arrangements: int    #: Number of arrangements.

	def __init__(self, radius: float) -> None:
		super().__init__()

		self._radius =       radius
		self._arrangements = 0

	def Resize(self, radius: float) -> None:
		self._radius = radius
		self._size =   None

	def _Arrange(self) -> None:
		self._size =          Size2D(2 * self._radius, 2 * self._radius)
		self._arrangements += 1

	def _CreateElements(self) -> tuple[Element2D[float], ...]:
		return (Circle(Point2D(self._radius, self._radius), self._radius), )


class Components(Testcase):
	def test_AbstractClass(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Component()

	def test_Size(self) -> None:
		"""A component is arranged once, and again after its content has changed."""
		disk = Disk(5)
		self.assertEqual(0, disk._arrangements)

		self.assertEqual(10, disk.Size.Width)
		self.assertEqual(10, disk.Size.Height)
		self.assertEqual(1, disk._arrangements)

		disk.Resize(7)
		self.assertEqual(14, disk.Size.Width)
		self.assertEqual(2, disk._arrangements)

	def test_Size_Copy(self) -> None:
		"""The size is a copy, so changing it doesn't change the component."""
		disk =            Disk(5)
		disk.Size.Width = 1

		self.assertEqual(10, disk.Size.Width)

	def test_Draw(self) -> None:
		disk =   Disk(5)
		first =  disk.Draw()
		second = disk.Draw(Offset2D(20, 30))

		self.assertIs(disk, first.Value)
		self.assertIsNone(first.Parent)
		self.assertIsNone(first.Ports)
		self.assertEqual(0, first.BoundingBox.MinX)
		self.assertEqual(20, second.BoundingBox.MinX)
		self.assertEqual(40, second.BoundingBox.MaxY)
		self.assertIsNot(first.Children[0], second.Children[0])
		self.assertEqual(1, disk._arrangements)

	def test_Draw_SVGAttributes(self) -> None:
		disk =   Disk(5)
		first =  disk.Draw()
		second = disk.Draw(identifier="legend", cssClasses=("pytooling-diagram-legend", ), tooltip="Legend")

		self.assertIsNone(first.Identifier)
		self.assertTupleEqual((), first.CSSClasses)
		self.assertIsNone(first.Tooltip)
		self.assertEqual("legend", second.Identifier)
		self.assertTupleEqual(("pytooling-diagram-legend", ), second.CSSClasses)
		self.assertEqual("Legend", second.Tooltip)

	def test_Draw_Offset(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Disk(5).Draw((1, 2))

		self.assertEqual("Parameter 'offset' is not of type 'Offset2D'.", str(context.exception))
