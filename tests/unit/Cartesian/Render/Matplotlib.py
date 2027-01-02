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
Unit tests for :mod:`pyTooling.Cartesian2D.Render.Matplotlib`.
"""
from importlib.util                          import find_spec
from math                                    import cos, radians, sin, sqrt
from pathlib                                 import Path
from struct                                  import unpack
from tempfile                                import TemporaryDirectory
from unittest                                import skipUnless
from unittest.mock                           import patch

from pyTooling.Cartesian2D                   import Angle, Point2D, Offset2D, Size2D, Vector2D, SweepDirection, \
                                                    Shapes, ArcCorner, ChamferCorner, \
                                                    LineSegment2D as GeometricLineSegment2D, \
                                                    ArcSegment2D as GeometricArcSegment2D, \
                                                    EllipticalArcSegment2D as GeometricEllipticalArcSegment2D, \
                                                    QuadraticBezierSegment2D as GeometricQuadraticBezierSegment2D, \
                                                    CubicBezierSegment2D as GeometricCubicBezierSegment2D
from pyTooling.Cartesian2D.Groups            import Group2D, Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Drawing           import TextAlignment, VerticalAnchor, LineStyle, FontStyle, RGBAColor, \
                                                    CurrentColor, Stroke, Fill, PatternFill, HatchFill, \
                                                    CrossHatchFill, DotFill, Font, LineSegment2D, ArcSegment2D, \
                                                    EllipticalArcSegment2D, QuadraticBezierSegment2D, \
                                                    CubicBezierSegment2D, Polygon, Rectangle, Square, CorneredPolygon, \
                                                    Circle, Ellipse, CircularSector, CircularSegment, Annulus, \
                                                    AnnularSector, EllipticalSector, EllipticalSegment, \
                                                    Path as DrawablePath, Polyline, Text
from pyTooling.Exceptions                    import MissingDependencyError
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibFormat, MatplotlibRenderer
from pyTooling.Testing                       import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


BLACK =          Stroke(1, RGBAColor(0, 0, 0))
PNG_SIGNATURE =  b"\x89PNG\r\n\x1a\n"
HAS_MATPLOTLIB = find_spec("matplotlib") is not None


def _CorneredPolygon() -> CorneredPolygon:
	return CorneredPolygon(
		(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2)),
		{0: ChamferCorner(0.5), 2: ArcCorner(1)},
		stroke=BLACK
	)


def _Canvas(*children: object, direction: YAxisDirection = YAxisDirection.Down) -> Canvas2D:
	return Canvas2D(direction, Size2D(100, 50), children)


def _PNGSize(png: bytes) -> tuple[int, int]:
	"""Read the width and height in pixels from a PNG image's header chunk."""
	return unpack(">II", png[16:24])


class Construction(Testcase):
	def test_Defaults(self) -> None:
		renderer = MatplotlibRenderer(Canvas2D())

		self.assertEqual(144, renderer.DPI)
		self.assertEqual(RGBAColor(255, 255, 255), renderer.Background)

	def test_Options(self) -> None:
		renderer = MatplotlibRenderer(Canvas2D(), dpi=72, background=None)

		self.assertEqual(72, renderer.DPI)
		self.assertIsNone(renderer.Background)

	def test_DPINone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = MatplotlibRenderer(Canvas2D(), dpi=None)

		self.assertEqual("Parameter 'dpi' is None.", str(context.exception))

	def test_DPIFloat(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(Canvas2D(), dpi=72.0)

		self.assertEqual("Parameter 'dpi' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_DPIZero(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = MatplotlibRenderer(Canvas2D(), dpi=0)

		self.assertEqual("Parameter 'dpi' isn't positive.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_BackgroundStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(Canvas2D(), background="white")

		self.assertEqual("Parameter 'background' is not of type 'Color'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FormatNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = MatplotlibRenderer(_Canvas()).Render(None)

		self.assertEqual("Parameter 'fileFormat' is None.", str(context.exception))

	def test_FormatInt(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(_Canvas()).Render(1)

		self.assertEqual("Parameter 'fileFormat' is not of type 'MatplotlibFormat'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_FormatString(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(_Canvas()).Render("png")

		self.assertEqual("Parameter 'fileFormat' is not of type 'MatplotlibFormat'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_FormatParse(self) -> None:
		self.assertIs(MatplotlibFormat.PNG, MatplotlibFormat.DEFAULT)
		self.assertIs(MatplotlibFormat.PDF, MatplotlibFormat.Parse("pdf"))
		self.assertIs(MatplotlibFormat.PNG, MatplotlibFormat.Parse(None))
		self.assertIs(MatplotlibFormat, MatplotlibRenderer.FORMATS)

	def test_MissingDependency(self) -> None:
		with patch.dict("sys.modules", {"matplotlib": None, "matplotlib.figure": None}):
			with self.assertRaises(MissingDependencyError) as context:
				_ = MatplotlibRenderer(_Canvas()).Render()

		self.assertIsInstance(context.exception.__cause__, ImportError)


@skipUnless(HAS_MATPLOTLIB, "Needs matplotlib, installed by the extra 'pyTooling[diagram]'.")
class Images(Testcase):
	def test_PNG(self) -> None:
		png = MatplotlibRenderer(_Canvas(Circle(Point2D(50, 25), 10, stroke=BLACK))).Render()

		self.assertEqual(PNG_SIGNATURE, png[:8])
		self.assertEqual((200, 100), _PNGSize(png))

	def test_PNG_DPI(self) -> None:
		png = MatplotlibRenderer(_Canvas(), dpi=72).Render()

		self.assertEqual((100, 50), _PNGSize(png))

	def test_PNG_Margin(self) -> None:
		png = MatplotlibRenderer(_Canvas(), margin=5, dpi=72).Render()

		self.assertEqual((110, 60), _PNGSize(png))

	def test_PNG_Transparent(self) -> None:
		png = MatplotlibRenderer(_Canvas(), background=None).Render()

		self.assertEqual(PNG_SIGNATURE, png[:8])

	def test_PDF(self) -> None:
		pdf = MatplotlibRenderer(_Canvas(Circle(Point2D(50, 25), 10, stroke=BLACK))).Render(MatplotlibFormat.PDF)

		self.assertEqual(b"%PDF", pdf[:4])

	def test_SVG(self) -> None:
		svg = MatplotlibRenderer(_Canvas(Text(Point2D(10, 20), "a & b"))).Render(MatplotlibFormat.SVG)

		self.assertIn(b"<svg", svg)
		self.assertIn(b"a &amp; b", svg)

	def test_Up(self) -> None:
		png = MatplotlibRenderer(_Canvas(Circle(Point2D(50, 25), 10, stroke=BLACK), direction=YAxisDirection.Up)).Render()

		self.assertEqual((200, 100), _PNGSize(png))

	def test_Element(self) -> None:
		canvas = Canvas2D()
		group =  Group2D(Offset2D(100, 200), parent=canvas)
		circle = Circle(Point2D(10, 20), 5, stroke=BLACK, parent=group)
		png =    MatplotlibRenderer(circle, dpi=72).Render()

		self.assertEqual((11, 11), _PNGSize(png))

	def test_Unsupported(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = MatplotlibRenderer(_Canvas(Shapes.Circle(Point2D(0, 0), 1))).Render()

		self.assertEqual("Element is not supported by 'MatplotlibRenderer'.", str(context.exception))

	def test_Write(self) -> None:
		with TemporaryDirectory() as directory:
			path = Path(directory) / "Drawing.png"
			MatplotlibRenderer(_Canvas()).Write(path)

			self.assertEqual(PNG_SIGNATURE, path.read_bytes()[:8])


@skipUnless(HAS_MATPLOTLIB, "Needs matplotlib, installed by the extra 'pyTooling[diagram]'.")
class Artists(Testcase):
	def _Artists(self, element: object, direction: YAxisDirection = YAxisDirection.Down) -> list:
		canvas = Canvas2D(direction, Size2D(100, 50), (element, ))
		return list(MatplotlibRenderer(canvas)._RenderElement(element))

	def test_LineSegment(self) -> None:
		artists = self._Artists(LineSegment2D(Point2D(1, 2), Point2D(3, 4), stroke=BLACK))

		self.assertEqual(1, len(artists))
		self.assertEqual([[1, 2], [3, 4]], artists[0].get_path().vertices.tolist())

	def test_ArcSegment(self) -> None:
		arc = ArcSegment2D(
			Point2D(0, 0), Point2D(20, 0), center=Point2D(10, 0), direction=SweepDirection.Counterclockwise, stroke=BLACK
		)
		vertices = self._Artists(arc)[0].get_path().vertices

		self.assertAlmostEqual(0, vertices[0][0])
		self.assertAlmostEqual(20, vertices[-1][0])
		self.assertAlmostEqual(-10, min(y for _, y in vertices))

	def test_ArcSegment_Clockwise(self) -> None:
		arc =      ArcSegment2D(Point2D(0, 0), Point2D(20, 0), center=Point2D(10, 0), direction=SweepDirection.Clockwise)
		vertices = self._Artists(arc)[0].get_path().vertices

		self.assertAlmostEqual(0, vertices[0][0])
		self.assertAlmostEqual(20, vertices[-1][0])
		self.assertAlmostEqual(10, max(y for _, y in vertices))

	def test_EllipticalArcSegment(self) -> None:
		"""The arc is the image of matplotlib's curves of the circular arc with the same angles."""
		arc =      EllipticalArcSegment2D(Point2D(5, 2), Point2D(1, 4), Point2D(1, 2), 4, 2, stroke=BLACK)
		path =     self._Artists(arc)[0].get_path()
		vertices = path.vertices.tolist()

		self.assertEqual([5, 2], vertices[0])
		self.assertAlmostEqual(1, vertices[-1][0])
		self.assertAlmostEqual(4, vertices[-1][1])
		self.assertAlmostEqual(1 + 4 * sqrt(2) / 2, vertices[3][0])
		self.assertAlmostEqual(2 + 2 * sqrt(2) / 2, vertices[3][1])
		self.assertEqual([path.MOVETO, *([path.CURVE4] * 6)], path.codes.tolist())

	def test_EllipticalArcSegment_Clockwise(self) -> None:
		"""A clockwise arc over three quarters of a tilted ellipse."""
		arc =      EllipticalArcSegment2D(
			Point2D(1, 6),
			Point2D(-1, 2),
			Point2D(1, 2),
			4,
			2,
			axisDirection=Vector2D(0, 1),
			direction=SweepDirection.Clockwise,
			stroke=BLACK
		)
		path =     self._Artists(arc)[0].get_path()
		vertices = path.vertices
		box =      path.get_extents()

		self.assertAlmostEqual(-1, vertices[-1][0])
		self.assertAlmostEqual(2, vertices[-1][1])
		self.assertAlmostEqual(3, box.x1, places=3)
		self.assertAlmostEqual(-2, box.y0, places=3)

	def test_QuadraticBezierSegment(self) -> None:
		path = self._Artists(QuadraticBezierSegment2D(Point2D(0, 0), Point2D(5, 10), Point2D(10, 0)))[0].get_path()

		self.assertEqual([[0, 0], [5, 10], [10, 0]], path.vertices.tolist())
		self.assertEqual([path.MOVETO, path.CURVE3, path.CURVE3], path.codes.tolist())

	def test_CubicBezierSegment(self) -> None:
		segment = CubicBezierSegment2D(Point2D(0, 0), Point2D(0, 10), Point2D(10, 10), Point2D(10, 0))
		path =    self._Artists(segment)[0].get_path()

		self.assertEqual([[0, 0], [0, 10], [10, 10], [10, 0]], path.vertices.tolist())
		self.assertEqual([path.MOVETO, path.CURVE4, path.CURVE4, path.CURVE4], path.codes.tolist())

	def test_Polygon(self) -> None:
		polygon = self._Artists(Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(0, 3)), stroke=BLACK))[0]

		self.assertEqual([[0, 0], [4, 0], [0, 3], [0, 0]], polygon.get_xy().tolist())

	def test_Rectangle(self) -> None:
		rectangle = Rectangle(Point2D(0, 0), Point2D(4, 0), Point2D(4, 2), Point2D(0, 2), stroke=BLACK)
		polygon =   self._Artists(rectangle)[0]

		self.assertEqual([[0, 0], [4, 0], [4, 2], [0, 2], [0, 0]], polygon.get_xy().tolist())

	def test_CorneredPolygon(self) -> None:
		"""A cornered polygon is a path patch of its outline; an arc becomes cubic Bezier curves."""
		path =     self._Artists(_CorneredPolygon())[0].get_path()
		vertices = path.vertices.tolist()

		self.assertEqual([[0.5, 0], [4, 0], [4, 1]], vertices[:3])
		self.assertEqual([[0, 2], [0, 0.5], [0.5, 0]], [[round(x, 9), round(y, 9)] for x, y in vertices[9:12]])
		self.assertEqual(2, max(y for _, y in vertices))
		self.assertEqual(path.CURVE4, path.codes[3])
		self.assertEqual(path.CLOSEPOLY, path.codes[-1])

	def test_Circle(self) -> None:
		circle = self._Artists(Circle(Point2D(5, 6), 2.5, stroke=BLACK))[0]

		self.assertEqual((5, 6), circle.center)
		self.assertEqual(2.5, circle.radius)

	def test_Ellipse(self) -> None:
		ellipse = self._Artists(Ellipse(Point2D(5, 6), 4, 2, direction=Vector2D(1, 1), stroke=BLACK))[0]

		self.assertEqual((5, 6), ellipse.center)
		self.assertEqual((8, 4), (ellipse.width, ellipse.height))
		self.assertAlmostEqual(45, ellipse.angle)

	def test_CircularSector(self) -> None:
		wedge = self._Artists(CircularSector(
			Point2D(5, 6),
			2.5,
			Angle.FromDegrees(30),
			Angle.FromDegrees(90),
			stroke=BLACK
		))[0]

		self.assertEqual((5, 6), wedge.center)
		self.assertEqual(2.5, wedge.r)
		self.assertEqual((30, 120), (wedge.theta1, wedge.theta2))
		self.assertIsNone(wedge.width)

	def test_CircularSegment(self) -> None:
		segment =  CircularSegment(Point2D(5, 6), 2, Angle.FromDegrees(0), Angle.FromDegrees(180), stroke=BLACK)
		path =     self._Artists(segment)[0].get_path()
		vertices = path.vertices.tolist()

		self.assertEqual([7, 6], vertices[0])
		self.assertAlmostEqual(3, vertices[-3][0])
		self.assertAlmostEqual(8, max(y for _, y in vertices))
		self.assertEqual(path.CLOSEPOLY, path.codes[-1])

	def test_Annulus(self) -> None:
		annulus = self._Artists(Annulus(Point2D(5, 6), 1, 2.5, stroke=BLACK))[0]

		self.assertEqual((5, 6), annulus.center)
		self.assertEqual((2.5, 2.5), annulus.radii)
		self.assertEqual(1.5, annulus.width)

	def test_AnnularSector(self) -> None:
		sector = AnnularSector(Point2D(5, 6), 1, 2.5, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=BLACK)
		wedge =  self._Artists(sector)[0]

		self.assertEqual((5, 6), wedge.center)
		self.assertEqual(2.5, wedge.r)
		self.assertEqual((30, 120), (wedge.theta1, wedge.theta2))
		self.assertEqual(1.5, wedge.width)

	def test_EllipticalSector(self) -> None:
		"""The outline's elliptical arc is the image of matplotlib's curves of the quarter circle."""
		sector =   EllipticalSector(Point2D(5, 6), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90), stroke=BLACK)
		path =     self._Artists(sector)[0].get_path()
		vertices = path.vertices.tolist()

		self.assertEqual([[5, 6], [9, 6]], vertices[:2])
		self.assertAlmostEqual(5 + 4 * sqrt(2) / 2, vertices[4][0])
		self.assertAlmostEqual(6 + 2 * sqrt(2) / 2, vertices[4][1])
		self.assertEqual([5, 8], vertices[7])
		self.assertEqual(
			[path.MOVETO, path.LINETO, *([path.CURVE4] * 6), path.LINETO, path.CLOSEPOLY],
			path.codes.tolist()
		)

	def test_EllipticalSegment(self) -> None:
		segment =  EllipticalSegment(Point2D(5, 6), 4, 2, Angle.FromDegrees(0), Angle.FromDegrees(90), stroke=BLACK)
		path =     self._Artists(segment)[0].get_path()
		vertices = path.vertices.tolist()

		self.assertEqual([9, 6], vertices[0])
		self.assertAlmostEqual(5 + 4 * sqrt(2) / 2, vertices[3][0])
		self.assertAlmostEqual(6 + 2 * sqrt(2) / 2, vertices[3][1])
		self.assertEqual([5, 8], vertices[6])
		self.assertEqual(
			[path.MOVETO, *([path.CURVE4] * 6), path.LINETO, path.CLOSEPOLY],
			path.codes.tolist()
		)

	def test_Path(self) -> None:
		segments = (
			GeometricLineSegment2D(Point2D(0, 0), Point2D(10, 0)),
			GeometricQuadraticBezierSegment2D(Point2D(10, 0), Point2D(5, 15), Point2D(0, 10)),
			GeometricCubicBezierSegment2D(Point2D(0, 10), Point2D(-5, 8), Point2D(-5, 2), Point2D(0, 0))
		)
		path = self._Artists(DrawablePath(segments, closed=True, stroke=BLACK))[0].get_path()

		self.assertEqual(
			[path.MOVETO, path.LINETO, path.CURVE3, path.CURVE3, path.CURVE4, path.CURVE4, path.CURVE4, path.CLOSEPOLY],
			path.codes.tolist()
		)

	def test_Path_Arc(self) -> None:
		segments = (
			GeometricLineSegment2D(Point2D(0, 0), Point2D(10, 0)),
			GeometricArcSegment2D(Point2D(10, 0), Point2D(10, 10), center=Point2D(10, 5), direction=SweepDirection.Clockwise)
		)
		vertices = self._Artists(DrawablePath(segments, stroke=BLACK))[0].get_path().vertices

		self.assertEqual([10, 0], vertices[1].tolist())
		self.assertAlmostEqual(10, vertices[-1][0])
		self.assertAlmostEqual(10, vertices[-1][1])
		self.assertAlmostEqual(5, min(x for x, _ in vertices[1:]))

	def test_Path_EllipticalArc(self) -> None:
		segments = (
			GeometricLineSegment2D(Point2D(0, 0), Point2D(4, 0)),
			GeometricEllipticalArcSegment2D(Point2D(4, 0), Point2D(0, 2), Point2D(0, 0), 4, 2),
			GeometricLineSegment2D(Point2D(0, 2), Point2D(0, 0))
		)
		path =     self._Artists(DrawablePath(segments, closed=True, stroke=BLACK))[0].get_path()
		vertices = path.vertices.tolist()

		self.assertEqual([4, 0], vertices[1])
		self.assertAlmostEqual(0, vertices[7][0])
		self.assertAlmostEqual(2, vertices[7][1])
		self.assertEqual(
			[path.MOVETO, path.LINETO, *([path.CURVE4] * 6), path.LINETO, path.CLOSEPOLY],
			path.codes.tolist()
		)

	def test_Polyline(self) -> None:
		path = self._Artists(Polyline((Point2D(0, 0), Point2D(10, 0), Point2D(10, 5)), stroke=BLACK))[0].get_path()

		self.assertEqual([[0, 0], [10, 0], [10, 5]], path.vertices.tolist())

	def test_Text(self) -> None:
		texts = self._Artists(Text(Point2D(5, 20), "a", alignment=TextAlignment.Center, font=Font("monospace", 8)))

		self.assertEqual(1, len(texts))
		self.assertEqual("a", texts[0].get_text())
		self.assertEqual((5, 20), texts[0].get_position())
		self.assertEqual("center", texts[0].get_horizontalalignment())
		self.assertEqual("baseline", texts[0].get_verticalalignment())
		self.assertEqual(8, texts[0].get_fontsize())

	def test_Text_Lines(self) -> None:
		text =  Text(Point2D(5, 20), "a\nb", font=Font("serif", 10), lineHeight=1.5, anchor=VerticalAnchor.Top)
		texts = self._Artists(text)

		self.assertEqual((5, 28), texts[0].get_position())
		self.assertEqual((5, 43), texts[1].get_position())

	def test_Text_Up(self) -> None:
		text =  Text(Point2D(5, 20), "a\nb", font=Font("serif", 10), lineHeight=1.5, anchor=VerticalAnchor.Top)
		texts = self._Artists(text, YAxisDirection.Up)

		self.assertEqual((5, 12), texts[0].get_position())
		self.assertEqual((5, -3), texts[1].get_position())

	def test_Text_Rotation(self) -> None:
		"""Each line at its anchor turned about the position; the angle negated, as the y-axis points down."""
		text =  Text(Point2D(5, 20), "a\nb", font=Font("serif", 10), lineHeight=1.5, anchor=VerticalAnchor.Top, rotation=90)
		texts = self._Artists(text)

		self.assertEqual((-3, 20), tuple(round(value, 6) for value in texts[0].get_position()))
		self.assertEqual((-18, 20), tuple(round(value, 6) for value in texts[1].get_position()))
		self.assertEqual(270, texts[0].get_rotation())

	def test_Text_Font(self) -> None:
		font = Font("serif", 10, bold=True, fontStyle=FontStyle.Italic)
		text = self._Artists(Text(Point2D(0, 0), "a", font=font))[0]

		self.assertEqual("bold", text.get_fontweight())
		self.assertEqual("italic", text.get_fontstyle())

	def test_Text_Stroke(self) -> None:
		text = self._Artists(Text(Point2D(0, 0), "a", stroke=BLACK))[0]

		self.assertEqual(1, len(text.get_path_effects()))

	def test_Group(self) -> None:
		group =  Group2D(Offset2D(10, 20), (Circle(Point2D(1, 2), 1, stroke=BLACK), ))
		circle = self._Artists(group)[0]

		self.assertEqual((11, 22), circle.center)

	def test_Group_SVGAttributes(self) -> None:
		"""The identifier, the CSS classes and the tooltip of a group are for SVG images only."""
		circle =  Circle(Point2D(1, 2), 1, stroke=BLACK)
		plain =   Group2D(Offset2D(10, 20), (circle.Copy(), ))
		tooltip = Group2D(Offset2D(10, 20), (circle, ), identifier="axis", cssClasses=("top", ), tooltip="Time")

		self.assertEqual(
			MatplotlibRenderer(_Canvas(plain)).Render(),
			MatplotlibRenderer(_Canvas(tooltip)).Render()
		)

	def test_Marker(self) -> None:
		group =  Group2D(Offset2D(10, 20))
		circle = Circle(Point2D(5, 5), 3, stroke=BLACK, parent=group)
		_ =      Shapes.Port("north", Offset2D(0, 3), marker=Circle(Point2D(1, 0), 1, stroke=BLACK), parent=circle)

		artists = self._Artists(group)

		self.assertEqual(2, len(artists))
		self.assertEqual((16, 28), artists[1].center)

	def test_Marker_OfGroup(self) -> None:
		group = Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1, stroke=BLACK), ))
		_ =     Shapes.Port("out", Offset2D(1, 0), marker=Circle(Point2D(0, 0), 1, stroke=BLACK), parent=group)

		artists = self._Artists(group)
		self.assertEqual(2, len(artists))
		self.assertEqual((11, 20), artists[1].center)


	def test_Label(self) -> None:
		group =     Group2D(Offset2D(10, 20))
		rectangle = Rectangle(Point2D(0, 0), Point2D(0, 20), Point2D(40, 20), Point2D(40, 0), stroke=BLACK, parent=group)
		_ =         Shapes.AreaLabel(
			"ab",
			Text(Point2D(0, 0), "ab"),
			Shapes.AreaLabelPlacement.OutsideTop,
			margin=2,
			parent=rectangle
		)

		artists = self._Artists(group)

		self.assertEqual(2, len(artists))
		self.assertEqual("ab", artists[1].get_text())
		self.assertEqual("center", artists[1].get_horizontalalignment())
		self.assertEqual((30, 16), artists[1].get_position())

	def test_Label_OfRotatedGroup(self) -> None:
		"""A group's label turns with the group; the angle is negated, as the y-axis points down."""
		group = Group2D(Offset2D(10, 20), (Circle(Point2D(1, 0), 1, stroke=BLACK), ), rotation=90)
		_ =     Shapes.AreaLabel("g", Text(Point2D(0, 0), "g"), Shapes.AreaLabelPlacement.Free, parent=group)

		artists = self._Artists(group)

		self.assertEqual(2, len(artists))
		self.assertEqual((10, 20), artists[1].get_position())
		self.assertEqual(270, artists[1].get_rotation())


@skipUnless(HAS_MATPLOTLIB, "Needs matplotlib, installed by the extra 'pyTooling[diagram]'.")
class Styles(Testcase):
	def _Circle(self, stroke: object = None, fill: object = None) -> object:
		circle = Circle(Point2D(0, 0), 1, stroke=stroke, fill=fill)
		canvas = Canvas2D(children=(circle, ))
		return list(MatplotlibRenderer(canvas)._RenderElement(circle))[0]

	def test_NoStyle(self) -> None:
		circle = self._Circle()

		self.assertEqual(0, circle.get_linewidth())
		self.assertEqual(0, circle.get_facecolor()[3])

	def test_Stroke(self) -> None:
		circle = self._Circle(stroke=Stroke(1.5, RGBAColor(255, 0, 0, 0.5)))

		self.assertEqual(1.5, circle.get_linewidth())
		self.assertEqual((1.0, 0.0, 0.0, 0.5), circle.get_edgecolor())

	def test_Stroke_Dashed(self) -> None:
		circle = self._Circle(stroke=Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dashed))

		self.assertEqual((0.0, (8.0, 4.0)), circle.get_linestyle())

	def test_Stroke_Dotted(self) -> None:
		circle = self._Circle(stroke=Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dotted))

		self.assertEqual((0.0, (2.0, 4.0)), circle.get_linestyle())

	def test_Stroke_CurrentColor(self) -> None:
		circle = self._Circle(stroke=Stroke(1, CurrentColor()))

		self.assertEqual((0.0, 0.0, 0.0, 1.0), circle.get_edgecolor())

	def test_Fill(self) -> None:
		circle = self._Circle(fill=Fill(RGBAColor(0, 0, 255)))

		self.assertEqual((0.0, 0.0, 1.0, 1.0), circle.get_facecolor())


class WaveFill(PatternFill):
	"""A pattern no renderer knows."""


@skipUnless(HAS_MATPLOTLIB, "Needs matplotlib, installed by the extra 'pyTooling[diagram]'.")
class Patterns(Testcase):
	def _Artists(self, element: object, direction: YAxisDirection = YAxisDirection.Down) -> list:
		canvas = Canvas2D(direction, Size2D(100, 50), (element, ))
		return list(MatplotlibRenderer(canvas)._RenderElement(element))

	def _Pixels(self, element: object) -> object:
		"""The red component of the pixels of a PNG image of 20 x 20 pixels; row 0 is y = 0."""
		from io               import BytesIO
		from matplotlib.image import imread

		canvas = Canvas2D(YAxisDirection.Down, Size2D(20, 20), (element, ))
		return imread(BytesIO(MatplotlibRenderer(canvas, dpi=72).Render()))[:, :, 0]

	def test_HatchFill(self) -> None:
		"""The lines are drawn before the outline, and cut off at the area's border."""
		square =         Rectangle(
			Point2D(0, 0), Point2D(8, 0), Point2D(8, 8), Point2D(0, 8), stroke=BLACK,
			fill=HatchFill(RGBAColor(0, 0, 255, 0.5), lineWidth=1.5, angle=0)
		)
		lines, outline = self._Artists(square)
		border, _ =      lines.get_transformed_clip_path_and_affine()

		self.assertListEqual([[0, 2], [8, 2], [0, 6], [8, 6], [0, 10], [8, 10]], lines.get_path().vertices.tolist())
		self.assertEqual((0.0, 0.0, 1.0, 0.5), lines.get_edgecolor())
		self.assertEqual(1.5, lines.get_linewidth())
		self.assertEqual(0, lines.get_facecolor()[3])
		self.assertListEqual([[0, 0], [8, 0], [8, 8], [0, 8], [0, 0]], border.vertices.tolist())
		self.assertEqual((0.0, 0.0, 0.0, 1.0), outline.get_edgecolor())
		self.assertEqual(0, outline.get_facecolor()[3])

	def test_Background(self) -> None:
		circle =               Circle(
			Point2D(5, 5), 3, fill=HatchFill(CurrentColor(), background=RGBAColor(255, 255, 0))
		)
		background, lines, _ = self._Artists(circle)
		extents =              background.get_path().get_extents()

		self.assertEqual((1.0, 1.0, 0.0, 1.0), background.get_facecolor())
		self.assertEqual(0, background.get_linewidth())
		self.assertEqual((0.0, 0.0, 0.0, 1.0), lines.get_edgecolor())
		for expected, value in zip((2, 2, 8, 8), extents.extents.tolist()):
			self.assertAlmostEqual(expected, value)

	def test_CrossHatchFill(self) -> None:
		square =   Square(
			Point2D(0, 0), Point2D(4, 0), Point2D(4, 4), Point2D(0, 4), fill=CrossHatchFill(CurrentColor(), angle=0)
		)
		lines, _ = self._Artists(square)

		self.assertListEqual(
			[[0, 2], [4, 2], [0, 6], [4, 6], [2, 0], [2, 4], [6, 0], [6, 4]], lines.get_path().vertices.tolist()
		)

	def test_DotFill(self) -> None:
		square =  Square(
			Point2D(0, 0), Point2D(3, 0), Point2D(3, 3), Point2D(0, 3),
			fill=DotFill(RGBAColor(0, 0, 255), radius=0.75, angle=0)
		)
		dots, _ = self._Artists(square)
		extents = dots.get_path().get_extents()

		self.assertEqual((0.0, 0.0, 1.0, 1.0), dots.get_facecolor())
		self.assertEqual(0, dots.get_linewidth())
		for expected, value in zip((1.25, 1.25, 2.75, 2.75), extents.extents.tolist()):
			self.assertAlmostEqual(expected, value)

	def test_Frame(self) -> None:
		"""A pattern is fixed to the origin of the drawing: the offset and the rotation of the group are taken back."""
		for direction in YAxisDirection:
			with self.subTest(direction=direction):
				fill =  HatchFill(CurrentColor(), distance=7, angle=20)
				group = Group2D(Offset2D(13, 11), (Circle(Point2D(1, 2), 9, fill=fill), ), rotation=65)
				lines = self._Artists(group, direction)[0]
				for x, y in lines.get_path().vertices.tolist():
					self.assertAlmostEqual(3.5, (y * cos(radians(20)) - x * sin(radians(20))) % 7)

	def test_Pixels(self) -> None:
		"""Lines of one pixel with a distance of 4 pixels from y = 1.5, cut off at the border, by the format PNG."""
		pixels = self._Pixels(Rectangle(
			Point2D(2, 0), Point2D(10, 0), Point2D(10, 20), Point2D(2, 20),
			fill=HatchFill(RGBAColor(0, 0, 0), lineWidth=2, angle=0)
		))

		self.assertListEqual([1, 0, 0, 1] * 5, pixels[:, 5].round().tolist())
		self.assertListEqual([1] * 2 + [0] * 8 + [1] * 10, pixels[2, :].round().tolist())

	def test_Pixels_Annulus(self) -> None:
		"""The hole of an annulus has no dots."""
		pixels = self._Pixels(
			Annulus(Point2D(10, 10), 5, 10, fill=HatchFill(RGBAColor(0, 0, 0), distance=1, lineWidth=0.9, angle=0))
		)

		self.assertLess(pixels[10, 2], 0.3)
		self.assertEqual(1, pixels[10, 10])

	def test_Unsupported(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = self._Artists(Circle(Point2D(0, 0), 1, fill=WaveFill(RGBAColor(0, 0, 0))))

		self.assertEqual("Pattern is not supported by 'MatplotlibRenderer'.", str(context.exception))
		self.assertEqual(1, len(context.exception.__notes__))


@skipUnless(HAS_MATPLOTLIB, "Needs matplotlib, installed by the extra 'pyTooling[diagram]'.")
class Rotation(Testcase):
	def _Artists(self, element: object, direction: YAxisDirection = YAxisDirection.Down) -> list:
		canvas = Canvas2D(direction, Size2D(100, 50), (element, ))
		return list(MatplotlibRenderer(canvas)._RenderElement(element))

	def test_CorneredPolygon(self) -> None:
		group =    Group2D(Offset2D(10, 0), (_CorneredPolygon(), ), rotation=90)
		vertices = self._Artists(group)[0].get_path().vertices.tolist()

		self.assertEqual(
			[[10, 0.5], [10, 4], [9, 4]],
			[[round(x, 9), round(y, 9)] for x, y in vertices[:3]]
		)
		self.assertAlmostEqual(8, min(x for x, _ in vertices))

	def test_Circle(self) -> None:
		group =  Group2D(Offset2D(10, 20), (Circle(Point2D(1, 2), 1, stroke=BLACK), ), rotation=90)
		circle = self._Artists(group)[0]

		self.assertAlmostEqual(8, circle.center[0])
		self.assertAlmostEqual(21, circle.center[1])

	def test_Polygon(self) -> None:
		polygon =  Polygon((Point2D(0, 0), Point2D(4, 0), Point2D(0, 3)), stroke=BLACK)
		group =    Group2D(Offset2D(10, 0), (polygon, ), rotation=180)
		vertices = self._Artists(group)[0].get_xy().tolist()

		self.assertEqual([[10, 0], [6, 0], [10, -3], [10, 0]], [[round(x, 9), round(y, 9)] for x, y in vertices])

	def test_LineSegment(self) -> None:
		group = Group2D(Offset2D(10, 0), (LineSegment2D(Point2D(1, 0), Point2D(2, 0), stroke=BLACK), ), rotation=90)
		path =  self._Artists(group)[0].get_path()

		self.assertEqual([[10, 1], [10, 2]], [[round(x, 9) + 0, round(y, 9) + 0] for x, y in path.vertices.tolist()])

	def test_Ellipse(self) -> None:
		group =   Group2D(Offset2D(10, 0), (Ellipse(Point2D(1, 0), 3, 1, stroke=BLACK), ), rotation=90)
		ellipse = self._Artists(group)[0]

		self.assertAlmostEqual(10, ellipse.center[0])
		self.assertAlmostEqual(1, ellipse.center[1])
		self.assertAlmostEqual(90, ellipse.angle)

	def test_CircularSector(self) -> None:
		sector = CircularSector(Point2D(1, 0), 3, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=BLACK)
		group =  Group2D(Offset2D(10, 0), (sector, ), rotation=90)
		wedge =  self._Artists(group)[0]

		self.assertAlmostEqual(10, wedge.center[0])
		self.assertAlmostEqual(1, wedge.center[1])
		self.assertEqual((120, 210), (wedge.theta1, wedge.theta2))

	def test_AnnularSector(self) -> None:
		sector = AnnularSector(Point2D(1, 0), 1, 3, Angle.FromDegrees(30), Angle.FromDegrees(90), stroke=BLACK)
		group =  Group2D(Offset2D(10, 0), (sector, ), rotation=180)
		wedge =  self._Artists(group)[0]

		self.assertAlmostEqual(9, wedge.center[0])
		self.assertAlmostEqual(0, wedge.center[1])
		self.assertEqual((210, 300), (wedge.theta1, wedge.theta2))

	def test_Text(self) -> None:
		group = Group2D(Offset2D(10, 0), (Text(Point2D(5, 0), "a"), ), rotation=90)
		text =  self._Artists(group, YAxisDirection.Up)[0]

		self.assertAlmostEqual(10, text.get_position()[0])
		self.assertAlmostEqual(5, text.get_position()[1])
		self.assertEqual(90, text.get_rotation())
		self.assertEqual("anchor", text.get_rotation_mode())

	def test_Text_Down(self) -> None:
		group = Group2D(Offset2D(10, 0), (Text(Point2D(5, 0), "a"), ), rotation=90)
		text =  self._Artists(group)[0]

		self.assertEqual(270, text.get_rotation())

	def test_Marker_OfGroup(self) -> None:
		group = Group2D(Offset2D(10, 20), (Circle(Point2D(0, 0), 1, stroke=BLACK), ), rotation=180)
		_ =     Shapes.Port("out", Offset2D(2, 0), marker=Circle(Point2D(1, 0), 1, stroke=BLACK), parent=group)

		marker = self._Artists(group)[1]
		self.assertAlmostEqual(7, marker.center[0])
		self.assertAlmostEqual(20, marker.center[1])

	def test_Canvas(self) -> None:
		circle = Circle(Point2D(5, 0), 1, stroke=BLACK)
		canvas = Canvas2D(YAxisDirection.Down, Size2D(100, 50), (circle, ), rotation=90)

		artist = list(MatplotlibRenderer(canvas)._RenderElement(circle))[0]
		self.assertAlmostEqual(0, artist.center[0])
		self.assertAlmostEqual(5, artist.center[1])
