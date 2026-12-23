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
Unit tests for :mod:`pyTooling.Cartesian2D.Render` - the base-class of all renderers.
"""
from pathlib                       import Path
from tempfile                      import TemporaryDirectory
from typing                        import Iterator

from pyTooling.Cartesian2D         import Angle, Point2D, Offset2D, Size2D, Cartesian2DError, Shapes, ArcCorner, \
                                          LineSegment2D as GeometricLineSegment2D
from pyTooling.Cartesian2D.Groups  import Group2D, Canvas2D, YAxisDirection, EmptyGroupError
from pyTooling.Cartesian2D.Drawing import VerticalAnchor, LineStyle, RGBAColor, Stroke, Font, LineSegment2D, \
                                          ArcSegment2D, EllipticalArcSegment2D, QuadraticBezierSegment2D, \
                                          CubicBezierSegment2D, Polygon, Trapezium, Parallelogram, Rectangle, Square, \
                                          Rhombus, Kite, RegularPolygon, CorneredPolygon, Circle, Ellipse, \
                                          CircularSector, CircularSegment, Annulus, AnnularSector, EllipticalSector, \
                                          EllipticalSegment, Path as DrawablePath, Polyline, Text
from pyTooling.Common              import StringEnum
from pyTooling.MetaClasses         import AbstractClassError
from pyTooling.Cartesian2D.Render  import Renderer
from pyTooling.Testing             import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class TextFormat(StringEnum):
	"""File format of the :class:`NameRenderer`."""

	Text = "txt"  #: A text file.


class NameRenderer(Renderer[str, str]):
	"""A renderer writing the name of the method each element is rendered by, one per line."""

	FORMATS = TextFormat

	def Render(self) -> str:
		element =  self._element
		children = element._children if isinstance(element, Canvas2D) else (element, )
		lines =    []
		for child in children:
			for line in self._RenderElement(child):
				lines.append(line)

		return "\n".join(lines)

	def _Encode(self, fileFormat: TextFormat) -> bytes:
		return self.Render().encode("utf-8")

	def _RenderLineSegment(self, segment: LineSegment2D) -> Iterator[str]:
		yield "LineSegment"

	def _RenderArcSegment(self, segment: ArcSegment2D) -> Iterator[str]:
		yield "ArcSegment"

	def _RenderEllipticalArcSegment(self, segment: EllipticalArcSegment2D) -> Iterator[str]:
		yield "EllipticalArcSegment"

	def _RenderQuadraticBezierSegment(self, segment: QuadraticBezierSegment2D) -> Iterator[str]:
		yield "QuadraticBezierSegment"

	def _RenderCubicBezierSegment(self, segment: CubicBezierSegment2D) -> Iterator[str]:
		yield "CubicBezierSegment"

	def _RenderPolygon(self, polygon: Polygon) -> Iterator[str]:
		yield "Polygon"

	def _RenderCorneredPolygon(self, polygon: CorneredPolygon) -> Iterator[str]:
		yield "CorneredPolygon"

	def _RenderCircle(self, circle: Circle) -> Iterator[str]:
		yield "Circle"

	def _RenderEllipse(self, ellipse: Ellipse) -> Iterator[str]:
		yield "Ellipse"

	def _RenderCircularSector(self, sector: CircularSector) -> Iterator[str]:
		yield "CircularSector"

	def _RenderCircularSegment(self, segment: CircularSegment) -> Iterator[str]:
		yield "CircularSegment"

	def _RenderAnnulus(self, annulus: Annulus) -> Iterator[str]:
		yield "Annulus"

	def _RenderAnnularSector(self, sector: AnnularSector) -> Iterator[str]:
		yield "AnnularSector"

	def _RenderEllipticalSector(self, sector: EllipticalSector) -> Iterator[str]:
		yield "EllipticalSector"

	def _RenderEllipticalSegment(self, segment: EllipticalSegment) -> Iterator[str]:
		yield "EllipticalSegment"

	def _RenderPath(self, path: DrawablePath) -> Iterator[str]:
		yield "Path"

	def _RenderText(self, text: Text) -> Iterator[str]:
		yield "Text"

	def _RenderGroup(self, group: Group2D) -> Iterator[str]:
		yield "Group"
		for child in group._children:
			for line in self._RenderElement(child):
				yield f"  {line}"

		for line in self._RenderMarkers(group):
			yield f"  {line}"

		for line in self._RenderLabels(group):
			yield f"  {line}"

	def _RenderMarker(self, port: Shapes.Port) -> Iterator[str]:
		yield f"Marker {port._id}"
		for line in self._RenderElement(port._marker):
			yield f"  {line}"

	def _RenderLabel(self, label: Shapes.Label) -> Iterator[str]:
		yield f"Label {label._text._content}"
		for line in self._RenderText(label._text):
			yield f"  {line}"


class DerivedCircle(Circle):
	"""A class derived from a drawable class."""


def _Corners(x: float, y: float, width: float, height: float) -> tuple[Point2D, Point2D, Point2D, Point2D]:
	return Point2D(x, y), Point2D(x + width, y), Point2D(x + width, y + height), Point2D(x, y + height)


class Construction(Testcase):
	def test_Renderer(self) -> None:
		with self.assertRaises(AbstractClassError):
			_ = Renderer(Canvas2D())

	def test_Canvas(self) -> None:
		canvas =   Canvas2D(YAxisDirection.Down)
		renderer = NameRenderer(canvas)

		self.assertIs(canvas, renderer.Element)
		self.assertIs(YAxisDirection.Down, renderer.Direction)
		self.assertEqual(0.0, renderer.Margin)

	def test_Element_InGroup(self) -> None:
		canvas =   Canvas2D(YAxisDirection.Down)
		group =    Group2D(parent=canvas)
		circle =   Circle(Point2D(0, 0), 1, parent=group)
		renderer = NameRenderer(circle)

		self.assertIs(circle, renderer.Element)
		self.assertIs(YAxisDirection.Down, renderer.Direction)

	def test_Element_WithoutCanvas(self) -> None:
		renderer = NameRenderer(Circle(Point2D(0, 0), 1))

		self.assertIs(YAxisDirection.Up, renderer.Direction)

	def test_Margin(self) -> None:
		renderer = NameRenderer(Canvas2D(), margin=4)

		self.assertEqual(4, renderer.Margin)

	def test_ElementNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = NameRenderer(None)

		self.assertEqual("Parameter 'element' is None.", str(context.exception))

	def test_ElementPoint(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = NameRenderer(Point2D(0, 0))

		self.assertEqual("Parameter 'element' is not of type 'Canvas2D' or 'Element2D'.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Cartesian2D.Point2D'."], context.exception.__notes__)

	def test_MarginNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = NameRenderer(Canvas2D(), margin=None)

		self.assertEqual("Parameter 'margin' is None.", str(context.exception))

	def test_MarginStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = NameRenderer(Canvas2D(), margin="4")

		self.assertEqual("Parameter 'margin' is not of type 'float' or 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_MarginNegative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = NameRenderer(Canvas2D(), margin=-1)

		self.assertEqual("Parameter 'margin' is negative.", str(context.exception))
		self.assertListEqual(["Got value '-1'."], context.exception.__notes__)


class Extents(Testcase):
	def test_Canvas_Size(self) -> None:
		canvas = Canvas2D(size=Size2D(40, 30))
		Circle(Point2D(100, 100), 5, parent=canvas)

		extent = NameRenderer(canvas).Extent

		self.assertEqual((0, 0, 40, 30), (extent.MinX, extent.MinY, extent.MaxX, extent.MaxY))

	def test_Canvas_Open(self) -> None:
		canvas = Canvas2D()
		Circle(Point2D(10, 20), 5, parent=canvas)

		extent = NameRenderer(canvas).Extent

		self.assertEqual((5, 15, 15, 25), (extent.MinX, extent.MinY, extent.MaxX, extent.MaxY))

	def test_Canvas_Margin(self) -> None:
		canvas = Canvas2D(size=Size2D(40, 30))

		extent = NameRenderer(canvas, margin=2).Extent

		self.assertEqual((-2, -2, 42, 32), (extent.MinX, extent.MinY, extent.MaxX, extent.MaxY))

	def test_Canvas_Empty(self) -> None:
		with self.assertRaises(EmptyGroupError):
			_ = NameRenderer(Canvas2D()).Extent

	def test_Element_InGroup(self) -> None:
		canvas = Canvas2D()
		group =  Group2D(Offset2D(100, 200), parent=canvas)
		circle = Circle(Point2D(10, 20), 5, parent=group)

		extent = NameRenderer(circle).Extent

		self.assertEqual((105, 215, 115, 225), (extent.MinX, extent.MinY, extent.MaxX, extent.MaxY))

	def test_Markers(self) -> None:
		canvas = Canvas2D()
		circle = Circle(Point2D(10, 20), 5, parent=canvas)
		_ =      Shapes.Port("east", Offset2D(5, 0), marker=Square(*_Corners(-2, -2, 4, 4)), parent=circle)

		self.assertTupleEqual((5, 15, 17, 25), NameRenderer(canvas).Extent.ToTuple())
		self.assertTupleEqual((5, 15, 17, 25), NameRenderer(circle).Extent.ToTuple())

	def test_Rotated(self) -> None:
		canvas = Canvas2D()
		group =  Group2D(Offset2D(100, 200), rotation=90, parent=canvas)
		circle = Circle(Point2D(10, 20), 5, parent=group)

		self.assertTupleEqual((75, 205, 85, 215), tuple(round(value, 9) for value in NameRenderer(canvas).Extent.ToTuple()))
		self.assertTupleEqual((75, 205, 85, 215), tuple(round(value, 9) for value in NameRenderer(circle).Extent.ToTuple()))


class Dispatch(Testcase):
	def test_Segments(self) -> None:
		canvas = Canvas2D()
		LineSegment2D(Point2D(0, 0), Point2D(1, 0), parent=canvas)
		ArcSegment2D(Point2D(0, 0), Point2D(2, 0), arcPoint=Point2D(1, 1), parent=canvas)
		EllipticalArcSegment2D(Point2D(2, 0), Point2D(0, 1), Point2D(0, 0), 2, 1, parent=canvas)
		QuadraticBezierSegment2D(Point2D(0, 0), Point2D(1, 1), Point2D(2, 0), parent=canvas)
		CubicBezierSegment2D(Point2D(0, 0), Point2D(1, 1), Point2D(2, 1), Point2D(3, 0), parent=canvas)

		self.assertEqual(
			"LineSegment\nArcSegment\nEllipticalArcSegment\nQuadraticBezierSegment\nCubicBezierSegment",
			NameRenderer(canvas).Render()
		)

	def test_Polygons(self) -> None:
		canvas = Canvas2D()
		Polygon((Point2D(0, 0), Point2D(1, 0), Point2D(0, 1)), parent=canvas)
		Trapezium(Point2D(0, 0), Point2D(4, 0), Point2D(3, 1), Point2D(1, 1), parent=canvas)
		Rectangle(*_Corners(0, 0, 2, 1), parent=canvas)
		Square(*_Corners(0, 0, 1, 1), parent=canvas)

		self.assertEqual("Polygon\nPolygon\nPolygon\nPolygon", NameRenderer(canvas).Render())

	def test_CorneredPolygon(self) -> None:
		canvas = Canvas2D()
		CorneredPolygon(_Corners(0, 0, 2, 1), {0: ArcCorner(0.5)}, parent=canvas)

		self.assertEqual("CorneredPolygon", NameRenderer(canvas).Render())

	def test_Quadrilaterals(self) -> None:
		canvas = Canvas2D()
		Parallelogram(Point2D(0, 0), Point2D(4, 0), Point2D(5, 2), Point2D(1, 2), parent=canvas)
		Rhombus(Point2D(0, 0), Point2D(2, 1), Point2D(3, 3), Point2D(1, 2), parent=canvas)
		Kite(Point2D(0, 0), Point2D(2, 3), Point2D(0, 5), Point2D(-2, 3), parent=canvas)

		self.assertEqual("Polygon\nPolygon\nPolygon", NameRenderer(canvas).Render())

	def test_RegularPolygon(self) -> None:
		canvas = Canvas2D()
		RegularPolygon.FromCenter(Point2D(0, 0), 5, 1, parent=canvas)

		self.assertEqual("Polygon", NameRenderer(canvas).Render())

	def test_Round(self) -> None:
		canvas = Canvas2D()
		Circle(Point2D(0, 0), 1, parent=canvas)
		Ellipse(Point2D(0, 0), 2, 1, parent=canvas)

		self.assertEqual("Circle\nEllipse", NameRenderer(canvas).Render())

	def test_Arcs(self) -> None:
		canvas = Canvas2D()
		CircularSector(Point2D(0, 0), 1, Angle.FromDegrees(0), Angle.FromDegrees(90), parent=canvas)
		CircularSegment(Point2D(0, 0), 1, Angle.FromDegrees(0), Angle.FromDegrees(90), parent=canvas)
		Annulus(Point2D(0, 0), 1, 2, parent=canvas)
		AnnularSector(Point2D(0, 0), 1, 2, Angle.FromDegrees(0), Angle.FromDegrees(90), parent=canvas)
		EllipticalSector(Point2D(0, 0), 2, 1, Angle.FromDegrees(0), Angle.FromDegrees(90), parent=canvas)
		EllipticalSegment(Point2D(0, 0), 2, 1, Angle.FromDegrees(0), Angle.FromDegrees(90), parent=canvas)

		self.assertEqual(
			"CircularSector\nCircularSegment\nAnnulus\nAnnularSector\nEllipticalSector\nEllipticalSegment",
			NameRenderer(canvas).Render()
		)

	def test_Paths(self) -> None:
		canvas = Canvas2D()
		DrawablePath((GeometricLineSegment2D(Point2D(0, 0), Point2D(1, 0)), ), parent=canvas)
		Polyline((Point2D(0, 0), Point2D(1, 0)), parent=canvas)

		self.assertEqual("Path\nPath", NameRenderer(canvas).Render())

	def test_Text(self) -> None:
		canvas = Canvas2D()
		Text(Point2D(0, 0), "text", parent=canvas)

		self.assertEqual("Text", NameRenderer(canvas).Render())

	def test_Group(self) -> None:
		canvas = Canvas2D()
		group =  Group2D(parent=canvas)
		Circle(Point2D(0, 0), 1, parent=group)

		self.assertEqual("Group\n  Circle", NameRenderer(canvas).Render())

	def test_Markers(self) -> None:
		canvas =    Canvas2D()
		rectangle = Rectangle(*_Corners(0, 0, 4, 2), parent=canvas)
		Shapes.Port("west", Offset2D(0, 1), parent=rectangle)
		Shapes.Port("east", Offset2D(4, 1), marker=Circle(Point2D(0, 0), 1), parent=rectangle)
		Circle(Point2D(0, 0), 1, parent=canvas)

		self.assertEqual("Polygon\nMarker east\n  Circle\nCircle", NameRenderer(canvas).Render())

	def test_Markers_InGroup(self) -> None:
		canvas = Canvas2D()
		group =  Group2D(parent=canvas)
		circle = Circle(Point2D(0, 0), 2, parent=group)
		Shapes.Port("north", Offset2D(0, 2), marker=Square(*_Corners(-1, -1, 2, 2)), parent=circle)

		self.assertEqual("Group\n  Circle\n  Marker north\n    Polygon", NameRenderer(canvas).Render())

	def test_Markers_OfGroup(self) -> None:
		canvas = Canvas2D()
		group =  Group2D(parent=canvas)
		Circle(Point2D(0, 0), 2, parent=group)
		Shapes.Port("in", Offset2D(-2, 0), parent=group)
		Shapes.Port("out", Offset2D(2, 0), marker=Square(*_Corners(-1, -1, 2, 2)), parent=group)

		self.assertEqual("Group\n  Circle\n  Marker out\n    Polygon", NameRenderer(canvas).Render())

	def test_Labels(self) -> None:
		"""The labels follow the shape and the markers of its ports, in insertion order."""
		canvas =    Canvas2D()
		rectangle = Rectangle(*_Corners(0, 0, 4, 2), parent=canvas)
		Shapes.AreaLabel("a", Text(Point2D(0, 0), "a"), parent=rectangle)
		Shapes.AreaLabel("b", Text(Point2D(0, 0), "b"), Shapes.AreaLabelPlacement.OutsideTop, parent=rectangle)
		Shapes.Port("east", Offset2D(4, 1), marker=Circle(Point2D(0, 0), 1), parent=rectangle)

		self.assertEqual("Polygon\nMarker east\n  Circle\nLabel a\n  Text\nLabel b\n  Text", NameRenderer(canvas).Render())

	def test_Labels_OfGroup(self) -> None:
		"""A group's labels are drawn inside the group, after the markers of its ports."""
		canvas = Canvas2D()
		group =  Group2D(parent=canvas)
		Circle(Point2D(0, 0), 2, parent=group)
		Shapes.Port("out", Offset2D(2, 0), marker=Square(*_Corners(-1, -1, 2, 2)), parent=group)
		Shapes.AreaLabel("g", Text(Point2D(0, 0), "g"), parent=group)

		self.assertEqual("Group\n  Circle\n  Marker out\n    Polygon\n  Label g\n    Text", NameRenderer(canvas).Render())

	def test_Marker_Geometry(self) -> None:
		canvas = Canvas2D()
		circle = Circle(Point2D(0, 0), 2, parent=canvas)
		Shapes.Port("north", Offset2D(0, 2), marker=Shapes.Circle(Point2D(0, 0), 1), parent=circle)

		with self.assertRaises(TypeError) as context:
			_ = NameRenderer(canvas).Render()

		self.assertEqual("Element is not supported by 'NameRenderer'.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Shapes.Circle'.",
				"Draw it with a drawable class of 'pyTooling.Cartesian2D.Drawing'."
			],
			context.exception.__notes__
		)

	def test_DerivedClass(self) -> None:
		canvas = Canvas2D()
		DerivedCircle(Point2D(0, 0), 1, parent=canvas)

		self.assertEqual("Circle", NameRenderer(canvas).Render())

	def test_Geometry(self) -> None:
		canvas = Canvas2D()
		Shapes.Circle(Point2D(0, 0), 1, parent=canvas)

		with self.assertRaises(TypeError) as context:
			_ = NameRenderer(canvas).Render()

		self.assertEqual("Element is not supported by 'NameRenderer'.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'pyTooling.Cartesian2D.Shapes.Circle'.",
				"Draw it with a drawable class of 'pyTooling.Cartesian2D.Drawing'."
			],
			context.exception.__notes__
		)


class Baselines(Testcase):
	def _Baselines(self, direction: YAxisDirection, anchor: VerticalAnchor, content: str) -> tuple[float, ...]:
		canvas = Canvas2D(direction)
		text =   Text(Point2D(0, 100), content, font=Font("serif", 10), anchor=anchor, lineHeight=1.5, parent=canvas)
		return NameRenderer(canvas)._Baselines(text)

	def test_Baseline(self) -> None:
		self.assertEqual((100, 115), self._Baselines(YAxisDirection.Down, VerticalAnchor.Baseline, "a\nb"))

	def test_Top(self) -> None:
		self.assertEqual((108, 123), self._Baselines(YAxisDirection.Down, VerticalAnchor.Top, "a\nb"))

	def test_Middle(self) -> None:
		self.assertEqual((95.5, 110.5), self._Baselines(YAxisDirection.Down, VerticalAnchor.Middle, "a\nb"))

	def test_Bottom(self) -> None:
		self.assertEqual((83, 98), self._Baselines(YAxisDirection.Down, VerticalAnchor.Bottom, "a\nb"))

	def test_Up(self) -> None:
		self.assertEqual((92, 77), self._Baselines(YAxisDirection.Up, VerticalAnchor.Top, "a\nb"))

	def test_BoundingBox(self) -> None:
		"""The first baseline is 0.8 font sizes below the top of the bounding box, the last one 0.2 above its bottom."""
		canvas =    Canvas2D(YAxisDirection.Down)
		text =      Text(Point2D(0, 100), "a\nb\nc", anchor=VerticalAnchor.Middle, parent=canvas)
		box =       text.BoundingBox
		baselines = NameRenderer(canvas)._Baselines(text)

		self.assertAlmostEqual(box.MinY + 8, baselines[0])
		self.assertAlmostEqual(box.MaxY - 2, baselines[-1])


class Helpers(Testcase):
	def test_DashPattern_Dashed(self) -> None:
		pattern = NameRenderer(Canvas2D())._DashPattern(Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dashed))

		self.assertEqual((8, 4), pattern)

	def test_DashPattern_Dotted(self) -> None:
		pattern = NameRenderer(Canvas2D())._DashPattern(Stroke(2, RGBAColor(0, 0, 0), LineStyle.Dotted))

		self.assertEqual((2, 4), pattern)

	def test_FormatNumber(self) -> None:
		self.assertEqual("12", Renderer._FormatNumber(12))
		self.assertEqual("1.5", Renderer._FormatNumber(1.5))
		self.assertEqual("0.333", Renderer._FormatNumber(1 / 3))
		self.assertEqual("1234567.25", Renderer._FormatNumber(1234567.25))

	def test_FormatNumber_NegativeZero(self) -> None:
		self.assertEqual("0", Renderer._FormatNumber(-0.0001))


class Writing(Testcase):
	def test_Write(self) -> None:
		canvas = Canvas2D()
		Circle(Point2D(0, 0), 1, parent=canvas)

		with TemporaryDirectory() as directory:
			path = Path(directory) / "sub" / "Drawing.txt"
			NameRenderer(canvas).Write(path)

			self.assertEqual("Circle", path.read_text())

	def test_PathNone(self) -> None:
		with self.assertRaises(ValueError) as context:
			NameRenderer(Canvas2D()).Write(None)

		self.assertEqual("Parameter 'path' is None.", str(context.exception))

	def test_PathStr(self) -> None:
		with self.assertRaises(TypeError) as context:
			NameRenderer(Canvas2D()).Write("Drawing.txt")

		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_PathSuffix(self) -> None:
		with self.assertRaises(ValueError) as context:
			NameRenderer(Canvas2D()).Write(Path("Drawing.svg"))

		self.assertEqual("Parameter 'path' has an unsupported file suffix.", str(context.exception))
		self.assertListEqual(["Got path 'Drawing.svg'.", "Supported file suffixes: .txt"], context.exception.__notes__)

	def test_Directory(self) -> None:
		canvas = Canvas2D()
		Circle(Point2D(0, 0), 1, parent=canvas)

		with TemporaryDirectory() as directory:
			blocker = Path(directory) / "file"
			blocker.write_text("")

			with self.assertRaises(Cartesian2DError) as context:
				NameRenderer(canvas).Write(blocker / "Drawing.txt")

			self.assertEqual(f"Directory '{blocker}' couldn't be created.", str(context.exception))

	def test_File(self) -> None:
		canvas = Canvas2D()
		Circle(Point2D(0, 0), 1, parent=canvas)

		with TemporaryDirectory() as directory:
			path = Path(directory) / "Drawing.txt"
			path.mkdir()

			with self.assertRaises(Cartesian2DError) as context:
				NameRenderer(canvas).Write(path)

			self.assertEqual(f"File '{path}' couldn't be written.", str(context.exception))
