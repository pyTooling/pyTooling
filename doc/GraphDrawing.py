# ==================================================================================================================== #
#             _____           _ _                                                                                      #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _                                                                          #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` |                                                                         #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |                                                                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, |                                                                         #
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
Drawings of small graphs and trees in this documentation, all in one style.

A page draws one by directive ``pytooling:canvas``:

.. code-block:: ReST

   .. pytooling:canvas::
      :caption: Children of the current node are marked in blue.

      from GraphDrawing import drawFamilyTree

      canvas = drawFamilyTree(marked=("child1", "child2", "child3"))
"""
from typing                         import ClassVar, Iterable, Mapping, Optional as Nullable, Sequence

from pyTooling.Cartesian2D          import ArcCorner, ChamferCorner, Corner
from pyTooling.Cartesian2D.Drawing  import ArrowMarker, CurrentColor, Fill, LineStyle, Marker, RGBAColor, Stroke
from pyTooling.Cartesian2D.Groups   import Canvas2D
from pyTooling.Graph                import Graph, Vertex
from pyTooling.Graph.Layout         import EdgeRoute, LayoutDirection, VertexPlacement
from pyTooling.Graph.Layout.Drawing import CanvasBuilder
from pyTooling.Graph.Layout.Layered import LayeredLayout


__all__ = ["drawGraph", "drawFamilyTree", "drawExampleGraph", "drawExampleStateMachine"]


class StyledCanvasBuilder(CanvasBuilder):
	"""
	Draws a graph, whose vertices and edges carry their style as key-value-pairs.

	A vertex has a ``style`` (:attr:`_STYLES`) and a ``shape`` (:attr:`_CORNERS`). An ``abstract`` one has a dashed
	outline. An edge can be ``dashed`` and ``bidirectional``.
	"""

	_BLACK:   ClassVar[Fill] = Fill(RGBAColor(0, 0, 0))        #: Labels on a light box.
	_WHITE:   ClassVar[Fill] = Fill(RGBAColor(255, 255, 255))  #: Labels on a dark box.
	_MARKER:  ClassVar[Marker] = ArrowMarker(7, 5)             #: Arrowhead of the edges.
	_STYLES:  ClassVar[dict[str, tuple[Fill, RGBAColor, Fill]]] = {
		"plain":   (Fill(RGBAColor(238, 238, 238)), RGBAColor(119, 119, 119), _BLACK),
		"current": (Fill(RGBAColor(153, 238, 153)), RGBAColor(68, 170, 68),   _BLACK),
		"marked":  (Fill(RGBAColor(170, 200, 255)), RGBAColor(51, 119, 255),  _BLACK),
		"root":    (Fill(RGBAColor(51, 102, 221)),  RGBAColor(34, 68, 170),   _WHITE)
	}  #: Area, outline and label of a box per style.
	_CORNERS: ClassVar[dict[str, Corner]] = {
		"box":      ArcCorner(4),
		"rounded":  ArcCorner(9),
		"decision": ChamferCorner(9)
	}  #: Corners of a box per shape.

	def _VertexFill(self, placement: VertexPlacement) -> Nullable[Fill]:
		return self._STYLES[placement.Vertex["style"]][0]

	def _VertexStroke(self, placement: VertexPlacement) -> Stroke:
		vertex = placement.Vertex
		return Stroke(1, self._STYLES[vertex["style"]][1], LineStyle.Dashed if vertex["abstract"] else LineStyle.Solid)

	def _VertexCorner(self, placement: VertexPlacement) -> Nullable[Corner]:
		return self._CORNERS[placement.Vertex["shape"]]

	def _LabelFill(self, placement: VertexPlacement) -> Fill:
		return self._STYLES[placement.Vertex["style"]][2]

	def _EdgeStroke(self, route: EdgeRoute) -> Stroke:
		return Stroke(1, CurrentColor(), LineStyle.Dashed if route.Edge["dashed"] else LineStyle.Solid)

	def _EdgeStartMarker(self, route: EdgeRoute) -> Nullable[Marker]:
		return self._MARKER if route.Edge["bidirectional"] else None

	def _EdgeEndMarker(self, route: EdgeRoute) -> Nullable[Marker]:
		return self._MARKER


def drawGraph(
	vertices:      Mapping[str, str],
	edges:         Iterable[tuple[str, str]],
	*,
	dashed:        Iterable[tuple[str, str]] = (),
	bidirectional: Sequence[tuple[str, str]] = (),
	edgeLabels:    Nullable[Mapping[tuple[str, str], str]] = None,
	entryPoints:   Sequence[str] = (),
	groups:        Nullable[Mapping[str, str]] = None,
	root:          Iterable[str] = (),
	current:       Iterable[str] = (),
	marked:        Iterable[str] = (),
	rounded:       Iterable[str] = (),
	decision:      Iterable[str] = (),
	abstract:      Iterable[str] = (),
	direction:     LayoutDirection = LayoutDirection.LeftToRight,
	mergeEdges:    bool = False
) -> Canvas2D:
	"""
	Lay out and draw a graph.

	:param vertices:      Labels of the vertices by their ID.
	:param edges:         Edges as pairs of the source's and destination's ID.
	:param dashed:        Optional, edges with a dashed line.
	:param bidirectional: Optional, edges with an arrowhead at both ends.
	:param edgeLabels:    Optional, labels of edges by the pair of IDs.
	:param entryPoints:   Optional, vertices the layout starts with.
	:param groups:        Optional, names of the frames around vertices by the vertex' ID.
	:param root:          Optional, vertices drawn in dark blue.
	:param current:       Optional, vertices drawn in green.
	:param marked:        Optional, vertices drawn in light blue.
	:param rounded:       Optional, vertices with round ends.
	:param decision:      Optional, vertices drawn as a hexagon.
	:param abstract:      Optional, vertices with a dashed outline.
	:param direction:     Optional, direction of the edges. Default: left to right.
	:param mergeEdges:    Optional, if ``True``, the edges of a vertex share a line. Default: ``False``.
	:returns:             The canvas holding the drawing.
	"""
	styles = {i: name for name, ids in (("marked", marked), ("current", current), ("root", root)) for i in ids}
	shapes = {i: name for name, ids in (("rounded", rounded), ("decision", decision)) for i in ids}
	labels = {} if edgeLabels is None else edgeLabels

	graph =   Graph()
	created = {}
	for vertexID, label in vertices.items():
		vertex =             Vertex(vertexID=vertexID, value=label, graph=graph)
		vertex["style"] =    styles.get(vertexID, "plain")
		vertex["shape"] =    shapes.get(vertexID, "box")
		vertex["abstract"] = vertexID in abstract
		created[vertexID] =  vertex

	for isDashed, isBidirectional, pairs in (
		(False, False, edges),
		(True,  False, dashed),
		(False, True,  bidirectional)
	):
		for source, destination in pairs:
			label =                 labels.get((source, destination), None)
			edge =                  created[source].EdgeToVertex(created[destination], edgeValue=label)
			edge["dashed"] =        isDashed
			edge["bidirectional"] = isBidirectional

	if len(entryPoints) > 0:
		graph.EntryPoints = [created[vertexID] for vertexID in entryPoints]

	layout = LayeredLayout(
		direction=direction,
		label=lambda vertex: f" {vertex.Value} " if vertex["shape"] == "decision" else vertex.Value,
		edgeLabel=lambda edge: edge.Value,
		group=None if groups is None else lambda vertex: groups.get(vertex.ID, None),
		vertexSpacing=10,
		componentSpacing=12,
		edgeSpacing=8,
		channelMargin=5 if len(bidirectional) == 0 else 9,
		arrowLength=7,
		mergeEdges=mergeEdges
	).Compute(graph)

	return StyledCanvasBuilder(
		margin=2,
		edgeCorner=ArcCorner(4),
		junctionSize=0.01,
		groupStroke=Stroke(1, CurrentColor(), LineStyle.Dashed)
	).Build(layout)


def drawFamilyTree(
	*,
	root:    Iterable[str] = (),
	current: Iterable[str] = ("me", ),
	marked:  Iterable[str] = ()
) -> Canvas2D:
	"""
	Draw the example tree of this documentation.

	:param root:    Optional, nodes drawn in dark blue.
	:param current: Optional, nodes drawn in green. Default: the node ``me``.
	:param marked:  Optional, nodes drawn in light blue.
	:returns:       The canvas holding the drawing.
	"""
	return drawGraph(
		{
			"root":        "Root",
			"dots":        "...",
			"node1":       "Node",
			"grandParent": "GrandParent",
			"node2":       "Node",
			"uncle":       "Uncle",
			"parent":      "Parent",
			"aunt":        "Aunt",
			"sibling1":    "Sibling",
			"me":          "Node",
			"sibling2":    "Sibling",
			"niece1":      "Niece",
			"nephew1":     "Nephew",
			"child1":      "Child",
			"child2":      "Child",
			"child3":      "Child",
			"niece2":      "Niece",
			"nephew2":     "Nephew",
			"grandChild1": "GrandChild",
			"grandChild2": "GrandChild"
		},
		(
			("root",        "dots"),
			("dots",        "node1"),
			("dots",        "grandParent"),
			("dots",        "node2"),
			("grandParent", "uncle"),
			("grandParent", "parent"),
			("grandParent", "aunt"),
			("parent",      "sibling1"),
			("parent",      "me"),
			("parent",      "sibling2"),
			("sibling1",    "niece1"),
			("sibling1",    "nephew1"),
			("me",          "child1"),
			("me",          "child2"),
			("me",          "child3"),
			("sibling2",    "niece2"),
			("sibling2",    "nephew2"),
			("child2",      "grandChild1"),
			("child2",      "grandChild2")
		),
		root=root,
		current=current,
		marked=marked,
		direction=LayoutDirection.TopToBottom,
		mergeEdges=True
	)


def drawExampleGraph() -> Canvas2D:
	"""
	Draw the example graph of this documentation. The backward-edges are dashed.

	:returns: The canvas holding the drawing.
	"""
	return drawGraph(
		{name: name for name in "ABCDEFGHI"},
		(
			("A", "B"), ("B", "E"), ("G", "F"), ("A", "C"), ("C", "G"),
			("G", "H"), ("H", "D"), ("I", "E"), ("E", "F"), ("F", "D")
		),
		dashed=(("D", "A"), ("D", "B"), ("F", "B")),
		entryPoints=("A", "I")
	)


def drawExampleStateMachine() -> Canvas2D:
	"""
	Draw the example statemachine of this documentation. The transitions back to the initial state are dashed.

	:returns: The canvas holding the drawing.
	"""
	return drawGraph(
		{name: name for name in (
			"Idle", "Check", "Prepare", "Read", "Finished", "Write", "Retry", "WriteWait", "ReadWait"
		)},
		(
			("Idle",      "Check"),
			("Check",     "Prepare"),
			("Prepare",   "Write"),
			("Write",     "WriteWait"),
			("WriteWait", "Finished"),
			("Check",     "Retry"),
			("Retry",     "Check"),
			("Idle",      "Prepare"),
			("Prepare",   "Read"),
			("Read",      "ReadWait"),
			("ReadWait",  "Finished")
		),
		dashed=(("Retry", "Idle"), ("Read", "Idle"), ("Finished", "Idle")),
		entryPoints=("Idle", ),
		root=("Idle", ),
		current=("Finished", ),
		direction=LayoutDirection.TopToBottom
	)
