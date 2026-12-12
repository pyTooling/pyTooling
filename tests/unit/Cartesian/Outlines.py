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
Unit tests for the outlines of :mod:`pyTooling.Cartesian2D.Shapes` - positions along a path and ports on an outline.
"""
from math                          import asinh, cos, pi, sin, sqrt

from pyTooling.Cartesian2D         import Angle, Point2D, Vector2D, Offset2D, LineSegment2D, ArcSegment2D, \
                                          EllipticalArcSegment2D, QuadraticBezierSegment2D, CubicBezierSegment2D, \
                                          SweepDirection, DuplicatePortError
from pyTooling.Cartesian2D.Shapes  import Port, Polygon, Rectangle, Square, Circle, Ellipse, CircularSector, \
                                          CircularSegment, Annulus, AnnularSector, EllipticalSector, \
                                          EllipticalSegment, Path, Polyline
from pyTooling.Cartesian2D.Groups  import Group2D
from pyTooling.Cartesian2D.Drawing import Circle as DrawableCircle, Path as DrawablePath
from pyTooling.Exceptions          import InvalidOperationError
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


def _Rectangle() -> Rectangle:
	"""A rectangle 40 wide and 20 high, its corners given clockwise."""
	return Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0))


def _Wire() -> Polyline:
	"""An open polyline 4 to the right, then 3 up."""
	return Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3)))


class Outlines(Testcase):
	def test_Polygon(self) -> None:
		polygon = Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(4, 1), Point2D(1, 1), Point2D(1, 3), Point2D(0, 3)))
		outline = polygon.Outline

		self.assertIs(Polyline, type(outline))
		self.assertTrue(outline.IsClosed)
		self.assertTupleEqual(
			((0, 0), (4, 0), (4, 1), (1, 1), (1, 3), (0, 3)),
			tuple(point.ToTuple() for point in outline.Points)
		)
		self.assertEqual(polygon.Perimeter, outline.Length)

	def test_Polygon_Segments(self) -> None:
		outline = _Rectangle().Outline

		self.assertEqual(4, len(outline.Segments))
		for segment in outline.Segments:
			self.assertIs(LineSegment2D, type(segment))

	def test_Polygon_Copies(self) -> None:
		"""The outline holds copies of the corners, without the polygon's ports and value."""
		rectangle = Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), value=42)
		port =      Port("east", Offset2D(40, 10), parent=rectangle)
		outline =   rectangle.Outline

		self.assertIsNot(rectangle.Points[0], outline.Points[0])
		self.assertIs(outline, outline.Points[0].Parent)
		self.assertIsNone(outline.Parent)
		self.assertIsNone(outline.Ports)
		self.assertIsNone(outline.Value)
		self.assertIs(rectangle, port.Parent)

	def test_Square(self) -> None:
		square =  Square(Point2D(1, 1), Point2D(3, 1), Point2D(3, 3), Point2D(1, 3))
		outline = square.Outline

		self.assertTupleEqual((1, 1), outline.Points[0].ToTuple())
		self.assertEqual(8.0, outline.Length)

	def test_Circle(self) -> None:
		outline = Circle(Point2D(1, 2), 3).Outline

		self.assertIs(Path, type(outline))
		self.assertTrue(outline.IsClosed)
		self.assertTupleEqual((4, 2), outline.Points[0].ToTuple())
		self.assertTupleEqual((-2, 2), outline.Points[1].ToTuple())

	def test_Circle_Segments(self) -> None:
		outline = Circle(Point2D(1, 2), 3).Outline

		self.assertEqual(2, len(outline.Segments))
		for segment in outline.Segments:
			self.assertIs(ArcSegment2D, type(segment))
			self.assertIs(SweepDirection.Counterclockwise, segment.Direction)
			self.assertAlmostEqual(3, segment.Radius)

	def test_Circle_Length(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		self.assertAlmostEqual(circle.Perimeter, circle.Outline.Length)

	def test_Ellipse(self) -> None:
		outline = Ellipse(Point2D(1, 2), 4, 2).Outline

		self.assertIs(Path, type(outline))
		self.assertTrue(outline.IsClosed)
		self.assertTupleEqual(
			((5, 2), (1, 4), (-3, 2), (1, 0)),
			tuple(point.ToTuple() for point in outline.Points)
		)

	def test_Ellipse_Segments(self) -> None:
		outline = Ellipse(Point2D(1, 2), 4, 2).Outline

		self.assertEqual(4, len(outline.Segments))
		for segment in outline.Segments:
			self.assertIs(CubicBezierSegment2D, type(segment))

	def test_Ellipse_ControlPoints(self) -> None:
		"""The first curve leaves the first axis' end upwards and arrives at the second axis' end from the right."""
		kappa = 4 * (sqrt(2) - 1) / 3
		curve = Ellipse(Point2D(1, 2), 4, 2).Outline.Segments[0]

		self.assertAlmostEqual(5, curve.ControlPoint1.X)
		self.assertAlmostEqual(2 + 2 * kappa, curve.ControlPoint1.Y)
		self.assertAlmostEqual(1 + 4 * kappa, curve.ControlPoint2.X)
		self.assertAlmostEqual(4, curve.ControlPoint2.Y)

	def test_Ellipse_Length(self) -> None:
		"""The approximated outline and Ramanujan's perimeter differ by less than 0.02 %."""
		ellipse = Ellipse(Point2D(1, 2), 4, 2)
		length =  sum(ellipse.Outline._SegmentLengths())

		self.assertLess(abs(length - ellipse.Perimeter), 2e-4 * ellipse.Perimeter)

	def test_Ellipse_OnEllipse(self) -> None:
		"""Points of the outline deviate from the ellipse by less than 0.03 % of the larger radius."""
		outline = Ellipse(Point2D(0, 0), 4, 2).Outline

		for index in range(48):
			point =  outline.PointAtFraction(index / 48)
			radius = sqrt(point.X ** 2 + point.Y ** 2)
			scale =  sqrt((point.X / 4) ** 2 + (point.Y / 2) ** 2)
			self.assertLess(abs(radius - radius / scale), 3e-4 * 4)

	def test_Ellipse_Rotated(self) -> None:
		"""The outline starts at the end of the first axis and runs counterclockwise."""
		ellipse = Ellipse(Point2D(1, 2), 4, 2, direction=Vector2D(1, 1))
		outline = ellipse.Outline

		self.assertAlmostEqual(1 + 2 * sqrt(2), outline.Points[0].X)
		self.assertAlmostEqual(2 + 2 * sqrt(2), outline.Points[0].Y)
		self.assertAlmostEqual(1 - sqrt(2), outline.Points[1].X)
		self.assertAlmostEqual(2 + sqrt(2), outline.Points[1].Y)
		self.assertGreater(outline._SignedArea(), 0)

	def test_CircularSector(self) -> None:
		"""The outline starts at the center and runs along the first radius, the arc and the second radius."""
		outline = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(90)).Outline
		first, arc, second = outline.Segments

		self.assertIs(Path, type(outline))
		self.assertTrue(outline.IsClosed)
		self.assertIs(LineSegment2D, type(first))
		self.assertIs(ArcSegment2D, type(arc))
		self.assertIs(LineSegment2D, type(second))
		self.assertIs(SweepDirection.Counterclockwise, arc.Direction)
		self.assertTupleEqual(((1, 2), (3, 2), (1, 4)), tuple(point.ToTuple() for point in outline.Points))

	def test_CircularSegment(self) -> None:
		"""The outline starts at the arc's start point and runs along the arc and back along the chord."""
		outline = CircularSegment(Point2D(1, 2), 2, Angle.FromDegrees(0), Angle.FromDegrees(90)).Outline
		arc, chord = outline.Segments

		self.assertTrue(outline.IsClosed)
		self.assertIs(ArcSegment2D, type(arc))
		self.assertIs(LineSegment2D, type(chord))
		self.assertTupleEqual(((3, 2), (1, 4)), tuple(point.ToTuple() for point in outline.Points))

	def test_CircularSegment_Length(self) -> None:
		for sweepAngle in (30, 180, 300):
			with self.subTest(sweepAngle=sweepAngle):
				segment = CircularSegment(Point2D(1, 2), 2, Angle.FromDegrees(45), Angle.FromDegrees(sweepAngle))

				self.assertAlmostEqual(segment.Perimeter, segment.Outline.Length)
				self.assertAlmostEqual(segment.Area, segment.Outline.SignedArea)

	def test_Annulus(self) -> None:
		"""The outline traces the outer circle counterclockwise; the hole is no part of it."""
		annulus = Annulus(Point2D(1, 2), 1, 3)
		outline = annulus.Outline

		self.assertTupleEqual(((4, 2), (-2, 2)), tuple(point.ToTuple() for point in outline.Points))
		for arc in outline.Segments:
			self.assertIs(SweepDirection.Counterclockwise, arc.Direction)

		self.assertAlmostEqual(annulus.OuterCircle.Perimeter, outline.Length)
		self.assertAlmostEqual(annulus.OuterCircle.Area, outline.SignedArea)

	def test_AnnularSector(self) -> None:
		"""The outline runs along the outer arc, inwards, back along the inner arc and outwards."""
		sector =  AnnularSector(Point2D(1, 2), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90))
		outline = sector.Outline
		outer, inwards, inner, outwards = outline.Segments

		self.assertTrue(outline.IsClosed)
		self.assertIs(SweepDirection.Counterclockwise, outer.Direction)
		self.assertIs(SweepDirection.Clockwise, inner.Direction)
		self.assertIs(LineSegment2D, type(inwards))
		self.assertIs(LineSegment2D, type(outwards))
		self.assertTupleEqual(((3, 2), (1, 4), (1, 3), (2, 2)), tuple(point.ToTuple() for point in outline.Points))

	def test_AnnularSector_Length(self) -> None:
		sector = AnnularSector(Point2D(1, 2), 1, 2, Angle.FromDegrees(30), Angle.FromDegrees(250))

		self.assertAlmostEqual(sector.Perimeter, sector.Outline.Length)
		self.assertAlmostEqual(sector.Area, sector.Outline.SignedArea)

	def test_EllipticalSector(self) -> None:
		"""The outline is a line, the elliptical arc and a line: its area and length are the sector's."""
		sector =  EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(135))
		outline = sector.Outline
		first, arc, second = outline.Segments

		self.assertTrue(outline.IsClosed)
		self.assertIs(LineSegment2D, type(first))
		self.assertIs(EllipticalArcSegment2D, type(arc))
		self.assertIs(LineSegment2D, type(second))
		self.assertIs(SweepDirection.Counterclockwise, arc.Direction)
		self.assertTupleEqual((1, 2), arc.Center.ToTuple())
		self.assertTupleEqual((4, 2), (arc.FirstRadius, arc.SecondRadius))
		self.assertTupleEqual((1, 2), outline.Points[0].ToTuple())
		self.assertTupleEqual((5, 2), outline.Points[1].ToTuple())
		self.assertAlmostEqual(sector.Area, outline.SignedArea)
		self.assertAlmostEqual(sector.Perimeter, outline.Length)

	def test_EllipticalSector_Tilted(self) -> None:
		"""The arc of the outline has the sector's ellipse, direction and angles."""
		sector = EllipticalSector(
			Point2D(0, 0),
			4,
			2,
			Angle.FromDegrees(10),
			Angle.FromDegrees(300),
			axisDirection=Vector2D(1, 1)
		)
		arc =    sector.Outline.Segments[1]

		self.assertTupleEqual(sector.AxisDirection.ToTuple(), arc.AxisDirection.ToTuple())
		self.assertTrue(sector.StartAngle.IsClose(arc.StartAngle))
		self.assertTrue(sector.SweepAngle.IsClose(arc.SweepAngle))
		self.assertAlmostEqual(sector.ArcLength, arc.Length)

	def test_EllipticalSector_OnEllipse(self) -> None:
		"""The points along the outline's arc are on the ellipse."""
		outline = EllipticalSector(
			Point2D(0, 0),
			4,
			2,
			Angle.FromDegrees(10),
			Angle.FromDegrees(300),
			axisDirection=Vector2D(1, 1)
		).Outline

		for fraction in (0.2, 0.35, 0.5, 0.65, 0.8):
			point = outline.PointAtFraction(fraction)
			u =     (point.X + point.Y) / sqrt(2)
			v =     (point.Y - point.X) / sqrt(2)
			scale = sqrt((u / 4) ** 2 + (v / 2) ** 2)
			self.assertAlmostEqual(1, scale, places=12)

	def test_EllipticalSegment(self) -> None:
		"""The outline is the elliptical arc and the chord: its area and length are the segment's."""
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(270))
		outline = segment.Outline
		arc, chord = outline.Segments

		self.assertTrue(outline.IsClosed)
		self.assertIs(EllipticalArcSegment2D, type(arc))
		self.assertIs(LineSegment2D, type(chord))
		self.assertIs(SweepDirection.Counterclockwise, arc.Direction)
		self.assertTupleEqual((1, 2), arc.Center.ToTuple())
		self.assertTupleEqual((4, 2), (arc.FirstRadius, arc.SecondRadius))
		self.assertTupleEqual((5, 2), outline.Points[0].ToTuple())
		self.assertTupleEqual((1, 0), outline.Points[1].ToTuple())
		self.assertAlmostEqual(segment.Area, outline.SignedArea)
		self.assertAlmostEqual(segment.Perimeter, outline.Length)

	def test_EllipticalSegment_Small(self) -> None:
		segment = EllipticalSegment(Point2D(1, 2), 4, 2, Angle.FromDegrees(30), Angle.FromDegrees(60))
		outline = segment.Outline

		self.assertAlmostEqual(segment.Area, outline.SignedArea)
		self.assertAlmostEqual(segment.Perimeter, outline.Length)

	def test_EllipticalSegment_Tilted(self) -> None:
		"""A tilted first axis and a sweep across 0 degrees: the outline's arc has the segment's ellipse and angles."""
		segment = EllipticalSegment(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(300),
			Angle.FromDegrees(200),
			axisDirection=Vector2D(3, 4)
		)
		outline = segment.Outline
		arc =     outline.Segments[0]

		self.assertTupleEqual(segment.AxisDirection.ToTuple(), arc.AxisDirection.ToTuple())
		self.assertTrue(segment.StartAngle.IsClose(arc.StartAngle))
		self.assertTrue(segment.SweepAngle.IsClose(arc.SweepAngle))
		self.assertAlmostEqual(segment.Area, outline.SignedArea)
		self.assertAlmostEqual(segment.Perimeter, outline.Length)
		self.assertEqual(segment.BoundingBox, outline.BoundingBox)

	def test_EllipticalSegment_OnEllipse(self) -> None:
		"""The points along the outline's arc are on the ellipse."""
		segment = EllipticalSegment(
			Point2D(0, 0),
			4,
			2,
			Angle.FromDegrees(-60),
			Angle.FromDegrees(120),
			axisDirection=Vector2D(1, 1)
		)
		outline = segment.Outline
		share =   segment.ArcLength / segment.Perimeter

		for index in range(1, 10):
			point = outline.PointAtFraction(index / 10 * share)
			u =     (point.X + point.Y) / sqrt(2)
			v =     (point.Y - point.X) / sqrt(2)
			scale = sqrt((u / 4) ** 2 + (v / 2) ** 2)
			self.assertAlmostEqual(1, scale, places=12)

	def test_CircularSector_Length(self) -> None:
		sector = CircularSector(Point2D(1, 2), 2, Angle.FromDegrees(30), Angle.FromDegrees(250))

		self.assertAlmostEqual(sector.Perimeter, sector.Outline.Length)
		self.assertAlmostEqual(sector.Area, sector.Outline.SignedArea)

	def test_Path_Open(self) -> None:
		path =    _Wire()
		outline = Path(path.Segments).Outline

		self.assertIs(Path, type(outline))
		self.assertFalse(outline.IsClosed)
		self.assertTupleEqual(((0, 0), (4, 0), (4, 3)), tuple(point.ToTuple() for point in outline.Points))

	def test_Path_Closed(self) -> None:
		path =    Path((
			LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			ArcSegment2D(Point2D(4, 0), Point2D(0, 0), center=Point2D(2, 0), direction=SweepDirection.Counterclockwise)
		), closed=True)
		outline = path.Outline

		self.assertTrue(outline.IsClosed)
		self.assertIs(ArcSegment2D, type(outline.Segments[1]))
		self.assertIsNot(path.Segments[1], outline.Segments[1])
		self.assertAlmostEqual(path.Length, outline.Length)

	def test_Path_Values(self) -> None:
		"""An outline is bare geometry: its edges have neither the values nor the key-value-pairs of the path's edges."""
		path =    Path((
			LineSegment2D(Point2D(0, 0), Point2D(4, 0), value="bottom", keyValuePairs={"layer": 1}),
			LineSegment2D(Point2D(4, 0), Point2D(4, 3), value="right", keyValuePairs={"layer": 2})
		))
		outline = path.Outline

		for edge in outline.Segments:
			with self.subTest(edge=edge):
				self.assertIsNone(edge.Value)
				self.assertEqual(0, len(edge))

		self.assertEqual("bottom", path.Segments[0].Value)
		self.assertEqual(1, path.Segments[0]["layer"])

	def test_Polyline(self) -> None:
		outline = _Wire().Outline

		self.assertIs(Polyline, type(outline))
		self.assertFalse(outline.IsClosed)
		self.assertEqual(7.0, outline.Length)

	def test_Drawable(self) -> None:
		"""A drawable shape's outline is a geometric path."""
		self.assertIs(Path, type(DrawableCircle(Point2D(0, 0), 1).Outline))
		self.assertIs(Path, type(DrawablePath(_Wire().Segments).Outline))

	def test_NotCached(self) -> None:
		"""Each access returns a new path, which follows a moved shape."""
		circle = Circle(Point2D(1, 2), 3)
		first =  circle.Outline
		circle.Move(Offset2D(10, 0))

		self.assertIsNot(first, circle.Outline)
		self.assertTupleEqual((14, 2), circle.Outline.Points[0].ToTuple())

	def test_ReadOnly(self) -> None:
		circle = Circle(Point2D(1, 2), 3)

		with self.assertRaises(AttributeError):
			circle.Outline = None


class PathPositions(Testcase):
	def test_PointAtFraction_Line(self) -> None:
		point = _Wire().PointAtFraction(2 / 7)

		self.assertAlmostEqual(2, point.X)
		self.assertAlmostEqual(0, point.Y)

	def test_PointAtFraction_Ends(self) -> None:
		wire = _Wire()

		self.assertTupleEqual((0, 0), wire.PointAtFraction(0).ToTuple())
		self.assertTupleEqual((4, 3), wire.PointAtFraction(1).ToTuple())

	def test_PointAtFraction_Joint(self) -> None:
		point = _Wire().PointAtFraction(4 / 7)

		self.assertAlmostEqual(4, point.X)
		self.assertAlmostEqual(0, point.Y)

	def test_PointAtFraction_NoOwner(self) -> None:
		self.assertIsNone(_Wire().PointAtFraction(0.5).Parent)

	def test_DirectionAtFraction_Line(self) -> None:
		self.assertTupleEqual((1, 0), _Wire().DirectionAtFraction(2 / 7).ToTuple())

	def test_DirectionAtFraction_Joint(self) -> None:
		"""At a joint, the direction is the one of the segment starting there."""
		self.assertTupleEqual((0, 1), _Wire().DirectionAtFraction(4 / 7).ToTuple())

	def test_DirectionAtFraction_End(self) -> None:
		self.assertTupleEqual((0, 1), _Wire().DirectionAtFraction(1).ToTuple())

	def test_DirectionAtFraction_Diagonal(self) -> None:
		direction = Polyline((Point2D(0, 0), Point2D(3, 4))).DirectionAtFraction(0.5)

		self.assertAlmostEqual(0.6, direction.XOffset)
		self.assertAlmostEqual(0.8, direction.YOffset)

	def test_NormalAtFraction_Line(self) -> None:
		"""The normal is on the right of the path's direction."""
		self.assertTupleEqual((0, -1), _Wire().NormalAtFraction(2 / 7).ToTuple())

	def test_ZeroLengthSegments(self) -> None:
		"""Segments without length are skipped, also at the path's end."""
		polyline = Polyline((Point2D(0, 0), Point2D(0, 0), Point2D(4, 0), Point2D(4, 0)))

		self.assertTupleEqual((1, 0), polyline.DirectionAtFraction(0).ToTuple())
		self.assertTupleEqual((1, 0), polyline.DirectionAtFraction(1).ToTuple())
		self.assertTupleEqual((4, 0), polyline.PointAtFraction(1).ToTuple())

	def test_Arc_Counterclockwise(self) -> None:
		outline = Circle(Point2D(1, 2), 3).Outline
		point =   outline.PointAtFraction(0.25)

		self.assertAlmostEqual(1, point.X)
		self.assertAlmostEqual(5, point.Y)

	def test_Arc_Counterclockwise_Direction(self) -> None:
		direction = Circle(Point2D(1, 2), 3).Outline.DirectionAtFraction(0.25)

		self.assertAlmostEqual(-1, direction.XOffset)
		self.assertAlmostEqual(0, direction.YOffset)

	def test_Arc_Counterclockwise_Normal(self) -> None:
		"""The normal of a counterclockwise outline points outwards."""
		normal = Circle(Point2D(1, 2), 3).Outline.NormalAtFraction(0.25)

		self.assertAlmostEqual(0, normal.XOffset)
		self.assertAlmostEqual(1, normal.YOffset)

	def test_Arc_Clockwise(self) -> None:
		"""A clockwise arc from (4, 0) through (2, -2) to (0, 0)."""
		path = Path((
			ArcSegment2D(Point2D(4, 0), Point2D(0, 0), center=Point2D(2, 0), direction=SweepDirection.Clockwise),
		))
		point =     path.PointAtFraction(0.5)
		direction = path.DirectionAtFraction(0.5)
		normal =    path.NormalAtFraction(0.5)

		self.assertAlmostEqual(2, point.X)
		self.assertAlmostEqual(-2, point.Y)
		self.assertAlmostEqual(-1, direction.XOffset)
		self.assertAlmostEqual(0, direction.YOffset)
		self.assertAlmostEqual(0, normal.XOffset)
		self.assertAlmostEqual(1, normal.YOffset)

	def test_Bezier_Quadratic(self) -> None:
		"""The symmetric curve's middle is its highest point, where it runs to the right."""
		path =      Path((QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 2), Point2D(4, 0)), ))
		point =     path.PointAtFraction(0.5)
		direction = path.DirectionAtFraction(0.5)

		self.assertAlmostEqual(2, point.X)
		self.assertAlmostEqual(1, point.Y)
		self.assertAlmostEqual(1, direction.XOffset)
		self.assertAlmostEqual(0, direction.YOffset)

	def test_NormalAtFraction_Clockwise(self) -> None:
		"""On a closed path running clockwise, the normal points outwards too: to the left of the path."""
		rectangle = Polyline((Point2D(0, 0), Point2D(0, 3), Point2D(4, 3), Point2D(4, 0)), closed=True)

		self.assertTupleEqual((0, 1), rectangle.DirectionAtFraction(1 / 14).ToTuple())
		self.assertTupleEqual((-1, 0), rectangle.NormalAtFraction(1 / 14).ToTuple())

	def test_NormalAtFraction_Counterclockwise(self) -> None:
		"""On a closed path running counterclockwise, the outward normal is the one on the right of the path."""
		rectangle = Polyline((Point2D(0, 0), Point2D(4, 0), Point2D(4, 3), Point2D(0, 3)), closed=True)

		self.assertTupleEqual((1, 0), rectangle.DirectionAtFraction(2 / 14).ToTuple())
		self.assertTupleEqual((0, -1), rectangle.NormalAtFraction(2 / 14).ToTuple())

	def test_Bezier_Quadratic_Normal(self) -> None:
		normal = Path((QuadraticBezierSegment2D(Point2D(0, 0), Point2D(2, 2), Point2D(4, 0)), )).NormalAtFraction(0)

		self.assertAlmostEqual(sqrt(0.5), normal.XOffset)
		self.assertAlmostEqual(-sqrt(0.5), normal.YOffset)

	def test_Bezier_Length(self) -> None:
		"""The length of a quadratic curve has a closed form."""
		curve = QuadraticBezierSegment2D(Point2D(0, 0), Point2D(1, 2), Point2D(2, 0))

		self.assertAlmostEqual(sqrt(5) + asinh(2) / 2, curve.Length, places=12)

	def test_Bezier_ArcLength(self) -> None:
		"""A cubic curve on a line runs slow at its ends: a third of its length isn't at a third of its parameter."""
		path =  Path((CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 0), Point2D(3, 0), Point2D(3, 0)), ))
		point = path.PointAtFraction(1 / 3)

		self.assertAlmostEqual(1, point.X, places=9)
		self.assertEqual(0, point.Y)

	def test_Bezier_ParameterAt(self) -> None:
		curve =  CubicBezierSegment2D(Point2D(0, 0), Point2D(6, 0), Point2D(0, 6), Point2D(6, 6))
		length = curve._LengthBetween(0, 1)
		t =      curve._ParameterAt(0.3 * length, length)

		self.assertAlmostEqual(0.3 * length, curve._LengthBetween(0, t), places=10)

	def test_Bezier_DegenerateTangent(self) -> None:
		"""A control point at the start point: the tangent is the limit towards the curve."""
		path = Path((QuadraticBezierSegment2D(Point2D(0, 0), Point2D(0, 0), Point2D(4, 0)), ))

		self.assertTupleEqual((1, 0), path.DirectionAtFraction(0).ToTuple())

	def test_EllipticalArc_Symmetric(self) -> None:
		"""The arc from -90 to 90 degrees is symmetric to the first axis: its middle is the end of the first axis."""
		arc =       EllipticalArcSegment2D.FromAngles(
			Point2D(1, 2),
			4,
			1,
			Angle.FromDegrees(-90),
			Angle.FromDegrees(180),
			axisDirection=Vector2D(0, 1)
		)
		path =      Path((arc, ))
		point =     path.PointAtFraction(0.5)
		direction = path.DirectionAtFraction(0.5)
		normal =    path.NormalAtFraction(0.5)

		self.assertAlmostEqual(1, point.X)
		self.assertAlmostEqual(6, point.Y)
		self.assertAlmostEqual(-1, direction.XOffset)
		self.assertAlmostEqual(0, direction.YOffset)
		self.assertAlmostEqual(0, normal.XOffset)
		self.assertAlmostEqual(1, normal.YOffset)

	def test_EllipticalArc_Clockwise(self) -> None:
		"""A clockwise arc runs back: the point at a quarter of its length is mirrored at the second axis."""
		counterclockwise = EllipticalArcSegment2D.FromAngles(Point2D(0, 0), 4, 2, Angle(degrees=0), Angle(degrees=180))
		clockwise =        EllipticalArcSegment2D.FromAngles(Point2D(0, 0), 4, 2, Angle(degrees=180), Angle(degrees=-180))
		point =            Path((counterclockwise, )).PointAtFraction(0.25)
		mirrored =         Path((clockwise, )).PointAtFraction(0.25)
		direction =        Path((clockwise, )).DirectionAtFraction(0.25)

		self.assertAlmostEqual(-point.X, mirrored.X)
		self.assertAlmostEqual(point.Y, mirrored.Y)
		self.assertGreater(direction.XOffset, 0)
		self.assertGreater(direction.YOffset, 0)

	def test_EllipticalArc_Circle(self) -> None:
		"""For equal radii, the distance along the arc is proportional to the angle."""
		path =  Path((EllipticalArcSegment2D.FromAngles(Point2D(0, 0), 2, 2, Angle(degrees=0), Angle(degrees=90)), ))
		point = path.PointAtFraction(1 / 3)

		self.assertAlmostEqual(sqrt(3), point.X)
		self.assertAlmostEqual(1, point.Y)

	def test_EllipticalArc_ArcLength(self) -> None:
		"""The distance to the found parametric angle along a flat arc is the requested one."""
		arc =    EllipticalArcSegment2D.FromAngles(Point2D(0, 0), 5, 1, Angle(degrees=20), Angle(degrees=250))
		length = arc.Length
		point =  Path((arc, )).PointAtFraction(0.3)
		angle =  arc._ParametricAngle(point)

		self.assertAlmostEqual(0.3 * length, arc._ArcLength(5, 1, 20, angle - 20), places=9)

	def test_EllipticalArc_Ends(self) -> None:
		arc =  EllipticalArcSegment2D.FromAngles(Point2D(0, 0), 4, 2, Angle(degrees=0), Angle(degrees=90))
		path = Path((arc, ))

		self.assertTupleEqual((4, 0), path.PointAtFraction(0).ToTuple())
		self.assertTupleEqual((0, 2), path.PointAtFraction(1).ToTuple())
		self.assertTupleEqual((0, 1), path.DirectionAtFraction(0).ToTuple())
		self.assertTupleEqual((-1, 0), path.DirectionAtFraction(1).ToTuple())

	def test_Mixed(self) -> None:
		"""A line of length 4 and a semicircle of length 2 pi: the arc's middle is at (4 + pi) / (4 + 2 pi)."""
		path =  Path((
			LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			ArcSegment2D(Point2D(4, 0), Point2D(4, 4), center=Point2D(4, 2), direction=SweepDirection.Counterclockwise)
		))
		point = path.PointAtFraction((4 + pi) / (4 + 2 * pi))

		self.assertAlmostEqual(6, point.X)
		self.assertAlmostEqual(2, point.Y)

	def test_UnitLength(self) -> None:
		"""Directions and normals of every segment kind have length 1."""
		path = Path((
			LineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			ArcSegment2D(Point2D(4, 0), Point2D(4, 4), center=Point2D(4, 2), direction=SweepDirection.Counterclockwise),
			QuadraticBezierSegment2D(Point2D(4, 4), Point2D(2, 6), Point2D(0, 4)),
			CubicBezierSegment2D(Point2D(0, 4), Point2D(-0.5, 4), Point2D(-1, 3), Point2D(-1, 2)),
			EllipticalArcSegment2D(Point2D(-1, 2), Point2D(0, 0), Point2D(0, 2), 2, 1, axisDirection=Vector2D(0, 1))
		), closed=True)

		for index in range(20):
			with self.subTest(fraction=index / 20):
				direction = path.DirectionAtFraction(index / 20)
				normal =    path.NormalAtFraction(index / 20)
				self.assertAlmostEqual(1, direction.XOffset ** 2 + direction.YOffset ** 2)
				self.assertAlmostEqual(0, direction.XOffset * normal.XOffset + direction.YOffset * normal.YOffset)


class PathPositionChecks(Testcase):
	def test_PointAtFraction_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Wire().PointAtFraction(None)

		self.assertEqual("Parameter 'fraction' is None.", str(context.exception))

	def test_PointAtFraction_Str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Wire().PointAtFraction("half")

		self.assertEqual("Parameter 'fraction' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_PointAtFraction_OutOfRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Wire().PointAtFraction(1.5)

		self.assertEqual("Parameter 'fraction' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '1.5'."], context.exception.__notes__)

	def test_PointAtFraction_Negative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Wire().PointAtFraction(-0.1)

		self.assertEqual("Parameter 'fraction' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '-0.1'."], context.exception.__notes__)

	def test_PointAtFraction_NoLength(self) -> None:
		path = Path((LineSegment2D(Point2D(1, 1), Point2D(1, 1)), ))

		with self.assertRaises(InvalidOperationError) as context:
			_ = path.PointAtFraction(0.5)

		self.assertEqual("Path has no length.", str(context.exception))
		self.assertListEqual(["Got Path(LineSegment2D((1, 1), (1, 1)), closed=False)."], context.exception.__notes__)

	def test_DirectionAtFraction_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Wire().DirectionAtFraction(None)

		self.assertEqual("Parameter 'fraction' is None.", str(context.exception))

	def test_DirectionAtFraction_Str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Wire().DirectionAtFraction("half")

		self.assertEqual("Parameter 'fraction' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_DirectionAtFraction_OutOfRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Wire().DirectionAtFraction(1.5)

		self.assertEqual("Parameter 'fraction' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '1.5'."], context.exception.__notes__)

	def test_DirectionAtFraction_NoLength(self) -> None:
		polyline = Polyline((Point2D(1, 1), Point2D(1, 1)))

		with self.assertRaises(InvalidOperationError) as context:
			_ = polyline.DirectionAtFraction(0.5)

		self.assertEqual("Polyline has no length.", str(context.exception))
		self.assertListEqual(["Got Polyline((1, 1), (1, 1))."], context.exception.__notes__)

	def test_NormalAtFraction_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Wire().NormalAtFraction(None)

		self.assertEqual("Parameter 'fraction' is None.", str(context.exception))

	def test_NormalAtFraction_Str(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = _Wire().NormalAtFraction("half")

		self.assertEqual("Parameter 'fraction' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_NormalAtFraction_OutOfRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = _Wire().NormalAtFraction(1.5)

		self.assertEqual("Parameter 'fraction' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '1.5'."], context.exception.__notes__)

	def test_NormalAtFraction_NoLength(self) -> None:
		path = Path((LineSegment2D(Point2D(1, 1), Point2D(1, 1)), ))

		with self.assertRaises(InvalidOperationError) as context:
			_ = path.NormalAtFraction(0.5)

		self.assertEqual("Path has no length.", str(context.exception))


class SignedAreas(Testcase):
	def test_Counterclockwise(self) -> None:
		self.assertAlmostEqual(9 * pi, Circle(Point2D(1, 2), 3).Outline.SignedArea)

	def test_Clockwise(self) -> None:
		self.assertEqual(-800, _Rectangle().Outline.SignedArea)

	def test_Bezier(self) -> None:
		"""Exact for the polynomials of a Bezier curve: the area under a parabola of height 2 over a width of 4."""
		path = Path((
			QuadraticBezierSegment2D(Point2D(4, 0), Point2D(2, 4), Point2D(0, 0)),
			LineSegment2D(Point2D(0, 0), Point2D(4, 0))
		), closed=True)

		self.assertAlmostEqual(16 / 3, path.SignedArea)

	def test_Arc_Clockwise(self) -> None:
		path = Path((
			ArcSegment2D(Point2D(0, 0), Point2D(4, 0), center=Point2D(2, 0), direction=SweepDirection.Clockwise),
			LineSegment2D(Point2D(4, 0), Point2D(0, 0))
		), closed=True)

		self.assertAlmostEqual(-2 * pi, path.SignedArea)

	def test_EllipticalArc(self) -> None:
		"""Half an ellipse above its first axis and back along the axis: a counterclockwise area of a * b * pi / 2."""
		path = Path((
			EllipticalArcSegment2D(Point2D(5, 2), Point2D(-3, 2), Point2D(1, 2), 4, 2),
			LineSegment2D(Point2D(-3, 2), Point2D(5, 2))
		), closed=True)

		self.assertAlmostEqual(4 * pi, path.SignedArea)

	def test_EllipticalArc_Clockwise(self) -> None:
		arc =  EllipticalArcSegment2D(
			Point2D(5, 2),
			Point2D(-3, 2),
			Point2D(1, 2),
			4,
			2,
			direction=SweepDirection.Clockwise
		)
		path = Path((arc, LineSegment2D(Point2D(-3, 2), Point2D(5, 2))), closed=True)

		self.assertAlmostEqual(-4 * pi, path.SignedArea)

	def test_EllipticalArc_Tilted(self) -> None:
		"""A closed path of three quarters of a tilted ellipse and two radii: the sector's area a * b * 3 pi / 4."""
		sector = EllipticalSector(
			Point2D(1, 2),
			4,
			2,
			Angle.FromDegrees(30),
			Angle.FromDegrees(270),
			axisDirection=Vector2D(3, 4)
		)

		self.assertAlmostEqual(6 * pi, sector.Outline.SignedArea)

	def test_Open(self) -> None:
		with self.assertRaises(InvalidOperationError) as context:
			_ = _Wire().SignedArea

		self.assertEqual("Polyline is open.", str(context.exception))
		self.assertListEqual(["An open path encloses no area."], context.exception.__notes__)


class OutlinePorts(Testcase):
	def test_Circle_SixPorts(self) -> None:
		circle = Circle(Point2D(1, 2), 3)
		for index in range(6):
			_ = Port.FromOutline(index, circle, index / 6)

		self.assertListEqual([0, 1, 2, 3, 4, 5], list(circle.Ports))
		for index, port in circle.Ports.items():
			with self.subTest(index=index):
				self.assertAlmostEqual(3 * cos(index * pi / 3), port.Offset.XOffset)
				self.assertAlmostEqual(3 * sin(index * pi / 3), port.Offset.YOffset)
				self.assertAlmostEqual(cos(index * pi / 3), port.Direction.XOffset)
				self.assertAlmostEqual(sin(index * pi / 3), port.Direction.YOffset)

	def test_Circle_Parent(self) -> None:
		circle = Circle(Point2D(1, 2), 3)
		port =   Port.FromOutline("east", circle, 0)

		self.assertIs(circle, port.Parent)
		self.assertIs(port, circle.Ports["east"])
		self.assertTupleEqual((4, 2), port.Position.ToTuple())

	def test_Rectangle_Clockwise(self) -> None:
		"""The corners run clockwise from (0, 0) upwards: the side midpoints are at 10, 40, 70 and 100 of 120."""
		rectangle = _Rectangle()
		west =      Port.FromOutline("west", rectangle, 10 / 120)
		north =     Port.FromOutline("north", rectangle, 40 / 120)
		east =      Port.FromOutline("east", rectangle, 70 / 120)
		south =     Port.FromOutline("south", rectangle, 100 / 120)

		self.assertTupleEqual((0, 10), west.Offset.ToTuple())
		self.assertTupleEqual((-1, 0), west.Direction.ToTuple())
		self.assertTupleEqual((20, 20), north.Offset.ToTuple())
		self.assertTupleEqual((0, 1), north.Direction.ToTuple())
		self.assertTupleEqual((40, 10), east.Offset.ToTuple())
		self.assertTupleEqual((1, 0), east.Direction.ToTuple())
		self.assertTupleEqual((20, 0), south.Offset.ToTuple())
		self.assertTupleEqual((0, -1), south.Direction.ToTuple())

	def test_Rectangle_Counterclockwise(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(40, 0), Point2D(40, 20), Point2D(0, 20))
		south =     Port.FromOutline("south", rectangle, 20 / 120)
		east =      Port.FromOutline("east", rectangle, 50 / 120)

		self.assertTupleEqual((20, 0), south.Offset.ToTuple())
		self.assertTupleEqual((0, -1), south.Direction.ToTuple())
		self.assertTupleEqual((40, 10), east.Offset.ToTuple())
		self.assertTupleEqual((1, 0), east.Direction.ToTuple())

	def test_EllipticalSector(self) -> None:
		"""A port on the sector's arc points outwards, perpendicular to the ellipse."""
		sector = EllipticalSector(Point2D(1, 2), 4, 2, Angle.FromDegrees(-90), Angle.FromDegrees(180))
		length = sector.Perimeter
		port =   Port.FromOutline("east", sector, (2 + sector.ArcLength / 2) / length)

		self.assertAlmostEqual(4, port.Offset.XOffset)
		self.assertAlmostEqual(0, port.Offset.YOffset)
		self.assertAlmostEqual(1, port.Direction.XOffset)
		self.assertAlmostEqual(0, port.Direction.YOffset)

	def test_Rectangle_Offset(self) -> None:
		"""The offset is relative to the first corner."""
		rectangle = Rectangle(Point2D(10, 10), Point2D(10, 30), Point2D(50, 30), Point2D(50, 10))
		east =      Port.FromOutline("east", rectangle, 70 / 120)

		self.assertTupleEqual((40, 10), east.Offset.ToTuple())
		self.assertTupleEqual((50, 20), east.Position.ToTuple())

	def test_Ellipse_Rotated(self) -> None:
		ellipse = Ellipse(Point2D(10, 10), 4, 2, direction=Vector2D(1, 1))
		first =   Port.FromOutline("first", ellipse, 0)
		second =  Port.FromOutline("second", ellipse, 0.25)

		self.assertAlmostEqual(2 * sqrt(2), first.Offset.XOffset)
		self.assertAlmostEqual(2 * sqrt(2), first.Offset.YOffset)
		self.assertAlmostEqual(sqrt(0.5), first.Direction.XOffset)
		self.assertAlmostEqual(sqrt(0.5), first.Direction.YOffset)
		self.assertAlmostEqual(-sqrt(2), second.Offset.XOffset)
		self.assertAlmostEqual(sqrt(2), second.Offset.YOffset)
		self.assertAlmostEqual(-sqrt(0.5), second.Direction.XOffset)
		self.assertAlmostEqual(sqrt(0.5), second.Direction.YOffset)

	def test_Path_Open(self) -> None:
		"""On an open path, the direction is the normal on the right; the offset is relative to the start point."""
		wire = Polyline((Point2D(2, 2), Point2D(6, 2)))
		port = Port.FromOutline("middle", wire, 0.5)

		self.assertTupleEqual((2, 0), port.Offset.ToTuple())
		self.assertTupleEqual((0, -1), port.Direction.ToTuple())

	def test_Path_Clockwise(self) -> None:
		"""A closed path running clockwise gets the outward normal too."""
		triangle = Polyline((Point2D(0, 0), Point2D(0, 4), Point2D(4, 0)), closed=True)
		port =     Port.FromOutline("west", triangle, 2 / (8 + 4 * sqrt(2)))

		self.assertTupleEqual((0, 2), port.Offset.ToTuple())
		self.assertTupleEqual((-1, 0), port.Direction.ToTuple())

	def test_Marker(self) -> None:
		marker = Square(Point2D(-1, -1), Point2D(-1, 1), Point2D(1, 1), Point2D(1, -1))
		port =   Port.FromOutline("east", Circle(Point2D(0, 0), 3), 0, marker=marker)

		self.assertIs(marker, port.Marker)
		self.assertIs(port, marker.Parent)

	def test_Moved(self) -> None:
		"""The port keeps its offset and moves with the shape."""
		circle = Circle(Point2D(0, 0), 3)
		port =   Port.FromOutline("east", circle, 0)
		circle.Move(Offset2D(5, 5))

		self.assertTupleEqual((3, 0), port.Offset.ToTuple())
		self.assertTupleEqual((8, 5), port.Position.ToTuple())


class OutlinePortChecks(Testcase):
	def test_PortIDNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Port.FromOutline(None, Circle(Point2D(0, 0), 3), 0)

		self.assertEqual("Parameter 'portID' is None.", str(context.exception))

	def test_ShapeNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Port.FromOutline("east", None, 0)

		self.assertEqual("Parameter 'shape' is None.", str(context.exception))

	def test_ShapeGroup(self) -> None:
		"""A group has no outline."""
		with self.assertRaises(TypeError) as context:
			_ = Port.FromOutline("east", Group2D(), 0)

		self.assertEqual("Parameter 'shape' is not of type 'Shape'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Groups.Group2D'."], context.exception.__notes__)

	def test_DuplicateID(self) -> None:
		circle = Circle(Point2D(0, 0), 3)
		_ =      Port.FromOutline("east", circle, 0)

		with self.assertRaises(DuplicatePortError) as context:
			_ = Port.FromOutline("east", circle, 0.5)

		self.assertEqual("Element has a port with this ID already.", str(context.exception))

	def test_FractionNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Port.FromOutline("east", Circle(Point2D(0, 0), 3), None)

		self.assertEqual("Parameter 'fraction' is None.", str(context.exception))

	def test_FractionStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = Port.FromOutline("east", Circle(Point2D(0, 0), 3), "0")

		self.assertEqual("Parameter 'fraction' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FractionOutOfRange(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = Port.FromOutline("east", Circle(Point2D(0, 0), 3), 2)

		self.assertEqual("Parameter 'fraction' is out of range 0..1.", str(context.exception))
		self.assertListEqual(["Got value '2'."], context.exception.__notes__)

	def test_NoLength(self) -> None:
		polyline = Polyline((Point2D(1, 1), Point2D(1, 1)))

		with self.assertRaises(InvalidOperationError) as context:
			_ = Port.FromOutline("east", polyline, 0)

		self.assertEqual("Outline of the shape has no length.", str(context.exception))
		self.assertListEqual(["Got Polyline((1, 1), (1, 1))."], context.exception.__notes__)
		self.assertIsNone(polyline.Ports)
