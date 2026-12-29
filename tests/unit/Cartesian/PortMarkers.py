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
Unit tests for the markers placed at ports: :class:`pyTooling.Cartesian2D.Drawing.PlacedMarker`.
"""
from copy                                    import copy, deepcopy
from typing                                  import Any, Sequence
from xml.etree.ElementTree                   import fromstring

from pyTooling.Cartesian2D                   import Point2D, Offset2D, Vector2D, Line2D
from pyTooling.Cartesian2D.Groups            import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Shapes            import Port, PortMarker
from pyTooling.Cartesian2D.Drawing           import RGBAColor, Stroke, Fill, MarkerPlacement, PlacedMarker, \
                                                    ArrowMarker, CircleMarker, RectangleMarker, ShapeMarker, Circle, \
                                                    Polygon, Rectangle
from pyTooling.Cartesian2D.Render.SVG        import SVGRenderer
from pyTooling.Cartesian2D.Render.TikZ       import TikZRenderer
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer
from pyTooling.MetaClasses                   import AbstractClassError
from pyTooling.Testing                       import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


BLACK = RGBAColor(0, 0, 0)
RED =   RGBAColor(255, 0, 0)
LINE =  Stroke(1, BLACK)


def _Rectangle(**arguments: Any) -> Rectangle:
	"""A drawable box of 40 by 20 at the origin."""
	return Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), stroke=LINE, **arguments)


def _East(marker: PortMarker, **arguments: Any) -> Port:
	"""A port in the middle of the east side of a drawable box."""
	return Port("east", Offset2D(40, 10), direction=Vector2D(2, 0), marker=marker, parent=_Rectangle(**arguments))


class Values(Testcase):
	def test_PortMarker(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = PortMarker()

	def test_Defaults(self) -> None:
		marker = ArrowMarker()
		placed = PlacedMarker(marker)

		self.assertIs(marker, placed.Marker)
		self.assertIs(MarkerPlacement.Centered, placed.Placement)
		self.assertFalse(placed.PointsInwards)

	def test_Parameters(self) -> None:
		marker = ArrowMarker()
		for arguments, exceptionType, message in (
			((None, ),                              ValueError, "Parameter 'marker' is None."),
			((LINE, ),                              TypeError,  "Parameter 'marker' is not of type 'Marker'."),
			((marker, None),                        ValueError, "Parameter 'placement' is None."),
			((marker, 1),                           TypeError,  "Parameter 'placement' is not of type 'MarkerPlacement'."),
			((marker, MarkerPlacement.Inside, None), ValueError, "Parameter 'pointsInwards' is None."),
			((marker, MarkerPlacement.Inside, 1),    TypeError,  "Parameter 'pointsInwards' is not of type 'bool'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = PlacedMarker(*arguments)

				self.assertEqual(message, str(context.exception))

	def test_Comparison(self) -> None:
		placed = PlacedMarker(ArrowMarker(), MarkerPlacement.Outside)
		equal =  PlacedMarker(ArrowMarker(), MarkerPlacement.Outside)

		self.assertTrue(placed == equal)
		self.assertFalse(placed != equal)
		self.assertEqual(hash(placed), hash(equal))
		self.assertTrue(placed != PlacedMarker(CircleMarker(), MarkerPlacement.Outside))
		self.assertTrue(placed != PlacedMarker(ArrowMarker(), MarkerPlacement.Inside))
		self.assertTrue(placed != PlacedMarker(ArrowMarker(), MarkerPlacement.Outside, True))

	def test_Comparison_TypeError(self) -> None:
		placed = PlacedMarker(ArrowMarker())
		for operator, compare in (
			("==", lambda: placed == ArrowMarker()),
			("!=", lambda: placed != ArrowMarker())
		):
			with self.subTest(operator=operator):
				with self.assertRaises(TypeError) as context:
					_ = compare()

				self.assertEqual(f"Second operand is not supported by {operator} operator.", str(context.exception))

	def test_repr(self) -> None:
		marker = ArrowMarker()

		self.assertEqual(
			f"PlacedMarker({marker!r}, Inside, pointsInwards=True)", repr(PlacedMarker(marker, MarkerPlacement.Inside, True))
		)


class Ports(Testcase):
	def _AssertPoints(self, expected: Sequence[tuple[float, float]], points: Sequence[Point2D]) -> None:
		self.assertEqual(len(expected), len(points))
		for (x, y), point in zip(expected, points):
			self.assertAlmostEqual(x, point.X)
			self.assertAlmostEqual(y, point.Y)

	def test_NoDirection(self) -> None:
		"""A placed marker is drawn along the port's direction, so the port needs one."""
		with self.assertRaises(ValueError) as context:
			_ = Port("east", Offset2D(40, 10), marker=PlacedMarker(ArrowMarker()))

		self.assertEqual(
			"Parameter 'direction' is None, while parameter 'marker' is drawn in the port's direction.",
			str(context.exception)
		)

	def test_NoMarker(self) -> None:
		self.assertTupleEqual((), Port("east", Offset2D(40, 10), parent=_Rectangle())._MarkerShapes())

	def test_Shared(self) -> None:
		"""One marker is drawn at several ports, in the direction of each."""
		placed = PlacedMarker(ArrowMarker(), MarkerPlacement.Outside)
		box =    _Rectangle()
		for direction, tip in (
			(Vector2D(1, 0),  (8, 0)),
			(Vector2D(-3, 0), (-8, 0)),
			(Vector2D(0, 1),  (0, 8)),
			(Vector2D(0, -1), (0, -8)),
			(Vector2D(3, 4),  (4.8, 6.4))
		):
			with self.subTest(direction=direction):
				port =       Port(direction, Offset2D(0, 0), direction=direction, marker=placed, parent=box)
				(arrow, ) = port._MarkerShapes()

				self.assertIs(placed, port.Marker)
				self.assertIs(port, arrow.Parent)
				self._AssertPoints((tip, ), arrow.Points[:1])

	def test_Placement(self) -> None:
		"""The tip and the base of an arrowhead, relative to the port."""
		for placement, pointsInwards, tip, base in (
			(MarkerPlacement.Centered, False, 4,  -4),
			(MarkerPlacement.Centered, True,  -4, 4),
			(MarkerPlacement.Outside,  False, 8,  0),
			(MarkerPlacement.Outside,  True,  0,  8),
			(MarkerPlacement.Inside,   False, 0,  -8),
			(MarkerPlacement.Inside,   True,  -8, 0)
		):
			with self.subTest(placement=placement.name, pointsInwards=pointsInwards):
				(arrow, ) = _East(PlacedMarker(ArrowMarker(), placement, pointsInwards))._MarkerShapes()

				front, left, right = arrow.Points

				self._AssertPoints(((tip, 0), ), (front, ))
				self.assertAlmostEqual(base, left.X)
				self.assertAlmostEqual(base, right.X)

	def test_Style(self) -> None:
		"""A marker takes the width and color of its shape's stroke, unless it has a style of its own."""
		stroke =     Stroke(2, RED)
		(plain, ) =  _East(PlacedMarker(CircleMarker()))._MarkerShapes()
		(styled, ) = _East(PlacedMarker(CircleMarker(stroke=stroke, fill=Fill(RED))))._MarkerShapes()

		self.assertIs(LINE, plain.Stroke)
		self.assertEqual(Fill(BLACK), plain.Fill)
		self.assertIs(stroke, styled.Stroke)
		self.assertEqual(Fill(RED), styled.Fill)

	def test_Style_Group(self) -> None:
		"""A group has no stroke, so only a marker with a stroke of its own is drawn at its port."""
		group =  Group2D()
		plain =  Port("plain", Offset2D(0, 0), direction=Vector2D(1, 0), marker=PlacedMarker(CircleMarker()), parent=group)
		styled = Port(
			"styled", Offset2D(0, 0), direction=Vector2D(1, 0), marker=PlacedMarker(CircleMarker(stroke=LINE)), parent=group
		)

		self.assertTupleEqual((), plain._MarkerShapes())
		self.assertEqual(1, len(styled._MarkerShapes()))

	def test_Mirror(self) -> None:
		"""A symmetric marker stays the same, a shape is mirrored."""
		half = Polygon((Point2D(0, 0), Point2D(-8, 4), Point2D(-8, 0)), fill=Fill(BLACK))
		for name, mirror in (
			("MirrorX",  lambda box: box.MirrorX()),
			("MirrorY",  lambda box: box.MirrorY()),
			("MirrorAt", lambda box: box.MirrorAt(Line2D(Vector2D(1, 1), 0)))
		):
			with self.subTest(name=name):
				placed = PlacedMarker(ArrowMarker())
				port =   _East(placed)
				mirror(port.Parent)

				self.assertIs(placed, port.Marker)

				port = _East(PlacedMarker(ShapeMarker(half, 8), MarkerPlacement.Outside))
				mirror(port.Parent)

				self.assertIs(MarkerPlacement.Outside, port.Marker.Placement)
				self.assertAlmostEqual(-4, port.Marker.Marker.Shape.Points[1].Y)

	def test_Rotate(self) -> None:
		port = _East(PlacedMarker(ArrowMarker(), MarkerPlacement.Outside))
		port.Parent.Rotate(90)
		(arrow, ) = port._MarkerShapes()

		self._AssertPoints(((0, 8), ), arrow.Points[:1])

	def test_Copy(self) -> None:
		placed = PlacedMarker(ArrowMarker())
		port =   _East(placed)
		for copied in (port.Copy(), copy(port), deepcopy(port), port.Parent.Copy().Ports["east"]):
			self.assertIs(placed, copied.Marker)

	def test_FromOutline(self) -> None:
		"""Ports on a circle's outline share a marker, which points away from its center at each of them."""
		circle = Circle(Point2D(0, 0), 10, stroke=LINE)
		placed = PlacedMarker(ArrowMarker(), MarkerPlacement.Outside)
		for index in range(6):
			port =      Port.FromOutline(index, circle, index / 6, marker=placed)
			(arrow, ) = port._MarkerShapes()
			tip =       arrow.Points[0]

			self.assertAlmostEqual(18 ** 2, (port.Position.X + tip.X) ** 2 + (port.Position.Y + tip.Y) ** 2)

	def test_BoundingBox(self) -> None:
		port = _East(PlacedMarker(RectangleMarker(6, 8), MarkerPlacement.Outside))

		self.assertTupleEqual((-0.5, -0.5, 46.5, 20.5), port.Parent.DecoratedBoundingBox.ToTuple())

	def test_BoundingBox_Rotated(self) -> None:
		port =  _East(PlacedMarker(RectangleMarker(6, 8), MarkerPlacement.Outside))
		group = Group2D(Offset2D(0, 0), (port.Parent, ), rotation=90)
		box =   Group2D(None, (group, )).DecoratedBoundingBox

		self.assertAlmostEqual(46.5, box.MaxY)
		self.assertAlmostEqual(-20.5, box.MinX)


class Rendering(Testcase):
	def test_SVG(self) -> None:
		canvas = Canvas2D(YAxisDirection.Down)
		canvas.AddChild(_East(PlacedMarker(RectangleMarker(), MarkerPlacement.Outside)).Parent)
		_, group = fromstring(SVGRenderer(canvas).Render())

		self.assertEqual("translate(40,10)", group.get("transform"))
		self.assertEqual("6,3 0,3 0,-3 6,-3", group[0].get("points"))

	def test_TikZ(self) -> None:
		canvas = Canvas2D(YAxisDirection.Up)
		canvas.AddChild(_East(PlacedMarker(RectangleMarker(), MarkerPlacement.Outside)).Parent)

		self.assertIn("(6,3) -- (0,3) -- (0,-3) -- (6,-3) -- cycle;", TikZRenderer(canvas).Render())

	def test_Matplotlib(self) -> None:
		canvas = Canvas2D()
		box =    _East(PlacedMarker(RectangleMarker(), MarkerPlacement.Outside)).Parent
		canvas.AddChild(box)
		_, marker = MatplotlibRenderer(canvas)._RenderElement(box)

		self.assertAlmostEqual(46, marker.get_xy()[0][0])
		self.assertAlmostEqual(13, marker.get_xy()[0][1])
