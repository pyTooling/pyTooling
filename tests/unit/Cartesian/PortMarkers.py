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
Unit tests for drawable markers at a :class:`pyTooling.Cartesian2D.Shapes.Port`.
"""
from copy                                    import copy, deepcopy
from typing                                  import Any, Sequence
from xml.etree.ElementTree                   import fromstring

from pyTooling.Cartesian2D                   import Point2D, Offset2D, Vector2D, Line2D
from pyTooling.Cartesian2D.Groups            import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Shapes            import Port, MarkerPlacement
from pyTooling.Cartesian2D.Drawing           import RGBAColor, Stroke, Fill, Marker, ArrowMarker, CircleMarker, \
                                                    RectangleMarker, ShapeMarker, Circle, Polygon, Rectangle
from pyTooling.Cartesian2D.Render.SVG        import SVGRenderer
from pyTooling.Cartesian2D.Render.TikZ       import TikZRenderer
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer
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


def _East(marker: Marker, placement: MarkerPlacement = MarkerPlacement.Centered, pointsInwards: bool = False) -> Port:
	"""A port in the middle of the east side of a drawable box."""
	return Port(
		"east", Offset2D(40, 10), direction=Vector2D(2, 0), marker=marker, markerPlacement=placement,
		markerPointsInwards=pointsInwards, parent=_Rectangle()
	)


class Parameters(Testcase):
	def test_Defaults(self) -> None:
		marker = ArrowMarker()
		port =   Port("east", Offset2D(40, 10), direction=Vector2D(1, 0), marker=marker)

		self.assertIs(marker, port.Marker)
		self.assertIs(MarkerPlacement.Centered, port.MarkerPlacement)
		self.assertFalse(port.MarkerPointsInwards)

	def test_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Port("east", Offset2D(40, 10), marker=LINE)

		self.assertEqual("Parameter 'marker' is not of type 'Shape', 'Group2D' or 'Marker'.", str(context.exception))

	def test_Placement(self) -> None:
		for keywords, exceptionType, message in (
			({"markerPlacement": None},     ValueError, "Parameter 'markerPlacement' is None."),
			({"markerPlacement": 1},        TypeError,  "Parameter 'markerPlacement' is not of type 'MarkerPlacement'."),
			({"markerPointsInwards": None}, ValueError, "Parameter 'markerPointsInwards' is None."),
			({"markerPointsInwards": 1},    TypeError,  "Parameter 'markerPointsInwards' is not of type 'bool'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = Port("east", Offset2D(40, 10), direction=Vector2D(1, 0), marker=ArrowMarker(), **keywords)

				self.assertEqual(message, str(context.exception))

	def test_Placement_Shape(self) -> None:
		"""The placement is only for a drawable marker: a shape is placed by its coordinates."""
		for name, value in (
			("markerPlacement",     MarkerPlacement.Outside),
			("markerPointsInwards", True)
		):
			with self.subTest(name=name):
				with self.assertRaises(ValueError) as context:
					_ = Port("a", Offset2D(0, 0), direction=Vector2D(1, 0), marker=Circle(Point2D(0, 0), 1), **{name: value})

				self.assertEqual(f"Parameter '{name}' is given without a drawable marker.", str(context.exception))

				with self.assertRaises(ValueError):
					_ = Port("b", Offset2D(0, 0), direction=Vector2D(1, 0), **{name: value})


class Ports(Testcase):
	def _AssertPoints(self, expected: Sequence[tuple[float, float]], points: Sequence[Point2D]) -> None:
		self.assertEqual(len(expected), len(points))
		for (x, y), point in zip(expected, points):
			self.assertAlmostEqual(x, point.X)
			self.assertAlmostEqual(y, point.Y)

	def test_NoDirection(self) -> None:
		"""A marker is drawn along the port's direction, so the port needs one."""
		with self.assertRaises(ValueError) as context:
			_ = Port("east", Offset2D(40, 10), marker=ArrowMarker())

		self.assertEqual(
			"Parameter 'direction' is None, while parameter 'marker' is drawn along it.",
			str(context.exception)
		)

	def test_NoMarker(self) -> None:
		self.assertTupleEqual((), Port("east", Offset2D(40, 10), parent=_Rectangle())._MarkerShapes())

	def test_Shared(self) -> None:
		"""One marker is drawn at several ports, in the direction of each."""
		marker = ArrowMarker()
		box =    _Rectangle()
		for direction, tip in (
			(Vector2D(1, 0),  (8, 0)),
			(Vector2D(-3, 0), (-8, 0)),
			(Vector2D(0, 1),  (0, 8)),
			(Vector2D(0, -1), (0, -8)),
			(Vector2D(3, 4),  (4.8, 6.4))
		):
			with self.subTest(direction=direction):
				port = Port(
					direction, Offset2D(0, 0), direction=direction, marker=marker, markerPlacement=MarkerPlacement.Outside,
					parent=box
				)

				(arrow, ) = port._MarkerShapes()

				self.assertIs(marker, port.Marker)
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
				(arrow, ) = _East(ArrowMarker(), placement, pointsInwards)._MarkerShapes()

				front, left, right = arrow.Points

				self._AssertPoints(((tip, 0), ), (front, ))
				self.assertAlmostEqual(base, left.X)
				self.assertAlmostEqual(base, right.X)

	def test_Style(self) -> None:
		"""A marker takes the width and color of its shape's stroke, unless it has a style of its own."""
		stroke =     Stroke(2, RED)
		(plain, ) =  _East(CircleMarker())._MarkerShapes()
		(styled, ) = _East(CircleMarker(stroke=stroke, fill=Fill(RED)))._MarkerShapes()

		self.assertIs(LINE, plain.Stroke)
		self.assertEqual(Fill(BLACK), plain.Fill)
		self.assertIs(stroke, styled.Stroke)
		self.assertEqual(Fill(RED), styled.Fill)

	def test_Style_Group(self) -> None:
		"""A group has no stroke, so only a marker with a stroke of its own is drawn at its port."""
		group =  Group2D()
		plain =  Port("plain", Offset2D(0, 0), direction=Vector2D(1, 0), marker=CircleMarker(), parent=group)
		styled = Port(
			"styled", Offset2D(0, 0), direction=Vector2D(1, 0), marker=CircleMarker(stroke=LINE), parent=group
		)

		self.assertTupleEqual((), plain._MarkerShapes())
		self.assertEqual(1, len(styled._MarkerShapes()))

	def test_Mirror(self) -> None:
		"""A symmetric marker stays the same, a shape is mirrored; the placement stays."""
		half = Polygon((Point2D(0, 0), Point2D(-8, 4), Point2D(-8, 0)), fill=Fill(BLACK))
		for name, mirror in (
			("MirrorX",  lambda box: box.MirrorX()),
			("MirrorY",  lambda box: box.MirrorY()),
			("MirrorAt", lambda box: box.MirrorAt(Line2D(Vector2D(1, 1), 0)))
		):
			with self.subTest(name=name):
				marker = ArrowMarker()
				port =   _East(marker)
				mirror(port.Parent)

				self.assertIs(marker, port.Marker)

				port = _East(ShapeMarker(half, 8), MarkerPlacement.Outside, True)
				mirror(port.Parent)

				self.assertIs(MarkerPlacement.Outside, port.MarkerPlacement)
				self.assertTrue(port.MarkerPointsInwards)
				self.assertAlmostEqual(-4, port.Marker.Shape.Points[1].Y)

	def test_Rotate(self) -> None:
		port = _East(ArrowMarker(), MarkerPlacement.Outside)
		port.Parent.Rotate(90)
		(arrow, ) = port._MarkerShapes()

		self._AssertPoints(((0, 8), ), arrow.Points[:1])

	def test_Copy(self) -> None:
		"""A copy shares the marker, and has the same placement."""
		marker = ArrowMarker()
		port =   _East(marker, MarkerPlacement.Inside, True)
		for copied in (port.Copy(), copy(port), deepcopy(port), port.Parent.Copy().Ports["east"]):
			self.assertIs(marker, copied.Marker)
			self.assertIs(MarkerPlacement.Inside, copied.MarkerPlacement)
			self.assertTrue(copied.MarkerPointsInwards)

	def test_FromOutline(self) -> None:
		"""Ports on a circle's outline share a marker, which points away from its center at each of them."""
		circle = Circle(Point2D(0, 0), 10, stroke=LINE)
		marker = ArrowMarker()
		for index in range(6):
			port = Port.FromOutline(index, circle, index / 6, marker=marker, markerPlacement=MarkerPlacement.Outside)

			(arrow, ) = port._MarkerShapes()
			tip =       arrow.Points[0]

			self.assertAlmostEqual(18 ** 2, (port.Position.X + tip.X) ** 2 + (port.Position.Y + tip.Y) ** 2)

	def test_BoundingBox(self) -> None:
		port = _East(RectangleMarker(6, 8), MarkerPlacement.Outside)

		self.assertTupleEqual((-0.5, -0.5, 46.5, 20.5), port.Parent.DecoratedBoundingBox.ToTuple())

	def test_BoundingBox_Rotated(self) -> None:
		port =  _East(RectangleMarker(6, 8), MarkerPlacement.Outside)
		group = Group2D(Offset2D(0, 0), (port.Parent, ), rotation=90)
		box =   Group2D(None, (group, )).DecoratedBoundingBox

		self.assertAlmostEqual(46.5, box.MaxY)
		self.assertAlmostEqual(-20.5, box.MinX)


class LinePositions(Testcase):
	def test_NoMarker(self) -> None:
		port = Port("east", Offset2D(40, 10), marker=Circle(Point2D(0, 0), 3), parent=_Rectangle())

		self.assertTupleEqual((40, 10), port.LinePosition.ToTuple())
		self.assertTupleEqual((40, 10), port.AbsoluteLinePosition.ToTuple())

	def test_Placement(self) -> None:
		"""A line outside of the shape ends at the marker's outer end, a line inside at its inner end."""
		for placement, outside, inside in (
			(MarkerPlacement.Centered, 44, 36),
			(MarkerPlacement.Outside,  48, 40),
			(MarkerPlacement.Inside,   40, 32)
		):
			for pointsInwards in (False, True):
				with self.subTest(placement=placement.name, pointsInwards=pointsInwards):
					port = _East(ArrowMarker(), placement, pointsInwards)

					self.assertTupleEqual((outside, 10), port.LinePosition.ToTuple())
					self.assertTupleEqual((outside, 10), port.AbsoluteLinePosition.ToTuple())
					self.assertTupleEqual((inside, 10), port._AbsoluteLineEnd(True).ToTuple())

	def test_Group(self) -> None:
		"""The absolute position follows the frame of the port's shape."""
		port = _East(ArrowMarker(), MarkerPlacement.Outside)
		_ =    Group2D(Offset2D(100, 0), (port.Parent, ), rotation=90)

		self.assertTupleEqual((48, 10), port.LinePosition.ToTuple())
		self.assertAlmostEqual(90, port.AbsoluteLinePosition.X)
		self.assertAlmostEqual(48, port.AbsoluteLinePosition.Y)


class Rendering(Testcase):
	def test_SVG(self) -> None:
		canvas = Canvas2D(YAxisDirection.Down)
		canvas.AddChild(_East(RectangleMarker(), MarkerPlacement.Outside).Parent)
		_, group = fromstring(SVGRenderer(canvas).Render())

		self.assertEqual("translate(40,10)", group.get("transform"))
		self.assertEqual("6,3 0,3 0,-3 6,-3", group[0].get("points"))

	def test_TikZ(self) -> None:
		canvas = Canvas2D(YAxisDirection.Up)
		canvas.AddChild(_East(RectangleMarker(), MarkerPlacement.Outside).Parent)

		self.assertIn("(6,3) -- (0,3) -- (0,-3) -- (6,-3) -- cycle;", TikZRenderer(canvas).Render())

	def test_Matplotlib(self) -> None:
		canvas = Canvas2D()
		box =    _East(RectangleMarker(), MarkerPlacement.Outside).Parent
		canvas.AddChild(box)
		_, marker = MatplotlibRenderer(canvas)._RenderElement(box)

		self.assertAlmostEqual(46, marker.get_xy()[0][0])
		self.assertAlmostEqual(13, marker.get_xy()[0][1])
