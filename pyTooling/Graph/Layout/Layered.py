# ==================================================================================================================== #
#             _____           _ _               ____                 _                                                 #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|_ __ __ _ _ __ | |__                                              #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |  _| '__/ _` | '_ \| '_ \                                             #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |_| | | | (_| | |_) | | | |                                            #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____|_|  \__,_| .__/|_| |_|                                            #
# |_|    |___/                          |___/                 |_|                                                      #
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
A layered layout of a directed graph, in the style of Sugiyama, Tagawa and Toda [#Sugiyama1981]_.

The vertices are put into layers, so that an edge points from a layer to a later one; every edge is then drawn in the
same direction, e.g. from top to bottom. This fits graphs, whose edges express an order: dependencies, a compile order,
a design hierarchy, a control flow. The layout runs in three phases:

1. **Cycle breaking:** a cycle can't point in one direction, so edges are reversed until no cycle is left (greedy
   heuristic of Eades, Lin and Smyth [#Eades1993]_: in a directed acyclic graph, no edge is reversed).
2. **Layer assignment:** the layers, for which the edges span as few layers as possible in total (network simplex of
   Gansner et al. [#Gansner1993]_), or each vertex in the layer after its deepest predecessor (longest path), see
   :class:`Layering`.
3. **Coordinate assignment:** each layer is packed and centered, its vertices in the graph's order.

Vertices without a connection between them (components) are laid out on their own and placed side by side. Equal input
gives equal output: every decision is made in the order of the graph's vertices and edges.

.. code-block:: python

   from pyTooling.Graph.Layout.Layered import LayeredLayout

   layout = LayeredLayout(label=lambda vertex: vertex.ID).Compute(graph)
   for placement in layout.Placements:
     print(placement.Label, placement.Layer, placement.BoundingBox)

.. seealso::

   :mod:`pyTooling.Graph.Layout`
      |rarr| The layout's data model.
   :mod:`pyTooling.Graph.Layout.Ranking`
      |rarr| The layer assignments.

.. rubric:: References

.. [#Sugiyama1981] K. Sugiyama, S. Tagawa, M. Toda: *Methods for Visual Understanding of Hierarchical System
   Structures*. IEEE Transactions on Systems, Man, and Cybernetics 11 (2), 1981, pp. 109-125,
   `doi:10.1109/TSMC.1981.4308636 <https://doi.org/10.1109/TSMC.1981.4308636>`__.
.. [#Eades1993] P. Eades, X. Lin, W. F. Smyth: *A fast and effective heuristic for the feedback arc set problem*.
   Information Processing Letters 47 (6), 1993, pp. 319-323,
   `doi:10.1016/0020-0190(93)90079-O <https://doi.org/10.1016/0020-0190(93)90079-O>`__.
.. [#Gansner1993] E. R. Gansner, E. Koutsofios, S. C. North, K.-P. Vo: *A technique for drawing directed graphs*. IEEE
   Transactions on Software Engineering 19 (3), 1993, pp. 214-230,
   `doi:10.1109/32.221135 <https://doi.org/10.1109/32.221135>`__.
"""
from __future__                     import annotations

from collections                    import deque
from enum                           import Enum
from typing                         import Callable, ClassVar, Iterable, Optional as Nullable

from pyTooling.Common               import getFullyQualifiedName
from pyTooling.Decorators           import export, readonly
from pyTooling.MetaClasses          import ExtendedType
from pyTooling.Graph                import BaseGraph, Graph, Subgraph, Vertex, Edge, NotInSameGraph
from pyTooling.Cartesian2D          import BoundingBox2D
from pyTooling.Cartesian2D.Drawing  import Font
from pyTooling.Graph.Layout         import LayoutDirection, LayoutError, VertexPlacement, GraphLayout
from pyTooling.Graph.Layout.Ranking import RankingMixin


_Font = Font
"""
Alias of :class:`~pyTooling.Cartesian2D.Drawing.Font` for annotations in a class with a property named ``Font``, which
the class body binds.
"""


@export
class Layering(Enum):
	"""Algorithm assigning the vertices of a layered layout to layers."""

	LongestPath =    0  #: The layer after the deepest predecessor; then vertices move, while that shortens their edges.
	NetworkSimplex = 1  #: The layers, for which the edges span as few layers as possible in total.


_Layering = Layering
"""
Alias of :class:`Layering` for annotations in a class with a property named ``Layering``, which the class body binds.
"""


@export
class LayeredLayout(RankingMixin, metaclass=ExtendedType, slots=True):
	"""
	Computes a layered layout of a directed graph.

	The settings are given once; :meth:`Compute` lays out any number of graphs with them. A vertex' box is as large as its
	label in :attr:`Font`, plus :attr:`Padding` on each side. The label is the vertex' value, its ID, or an empty text,
	unless a function computing it is given.
	"""

	_LINE_HEIGHT: ClassVar[float] = 1.2  #: Distance of two baselines of a label, as a factor of the font size.

	_direction:        LayoutDirection                    #: Direction, in which the edges point.
	_layering:         _Layering                          #: Algorithm assigning the vertices to layers.
	_font:             _Font                              #: Font of the labels.
	_padding:          float                              #: Distance between a label and its box.
	_vertexSpacing:    float                              #: Smallest gap between two boxes in a layer.
	_componentSpacing: float                              #: Gap between two components.
	_layerSpacing:     float                              #: Gap between two layers.
	_label:            Nullable[Callable[[Vertex], str]]  #: Function computing a vertex' label.

	def __init__(
		self,
		*,
		direction:        LayoutDirection = LayoutDirection.TopToBottom,
		layering:         _Layering = Layering.NetworkSimplex,
		font:             _Font = Font("monospace", 10),
		padding:          float = 4,
		vertexSpacing:    float = 20,
		componentSpacing: float = 30,
		layerSpacing:     float = 30,
		label:            Nullable[Callable[[Vertex], str]] = None
	) -> None:
		"""
		Initializes a layered layout with its settings.

		:param direction:        Optional, direction, in which the edges point from layer to layer. Default:
		                         ``LayoutDirection.TopToBottom``.
		:param layering:         Optional, algorithm assigning the vertices to layers. Default:
		                         ``Layering.NetworkSimplex``.
		:param font:             Optional, font of the labels, which sizes the boxes. Default: ``Font("monospace", 10)``.
		:param padding:          Optional, distance between a label and the border of its box. Default: ``4``.
		:param vertexSpacing:    Optional, smallest gap between two boxes of a layer. Default: ``20``.
		:param componentSpacing: Optional, gap between two components placed side by side. Default: ``30``.
		:param layerSpacing:     Optional, gap between two layers. Default: ``30``.
		:param label:            Optional, function returning the label of a vertex. Default: ``None``, which labels a
		                         vertex with its value, its ID, or an empty text.
		:raises ValueError:      If parameter 'direction' is None.
		:raises TypeError:       If parameter 'direction' is not of type :class:`~pyTooling.Graph.Layout.LayoutDirection`.
		:raises ValueError:      If parameter 'layering' is None.
		:raises TypeError:       If parameter 'layering' is not of type :class:`Layering`.
		:raises ValueError:      If parameter 'font' is None.
		:raises TypeError:       If parameter 'font' is not of type :class:`~pyTooling.Cartesian2D.Drawing.Font`.
		:raises ValueError:      If parameter 'padding' is None.
		:raises TypeError:       If parameter 'padding' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'padding' is negative.
		:raises ValueError:      If parameter 'vertexSpacing' is None.
		:raises TypeError:       If parameter 'vertexSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'vertexSpacing' is negative.
		:raises ValueError:      If parameter 'componentSpacing' is None.
		:raises TypeError:       If parameter 'componentSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'componentSpacing' is negative.
		:raises ValueError:      If parameter 'layerSpacing' is None.
		:raises TypeError:       If parameter 'layerSpacing' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'layerSpacing' isn't positive.
		:raises TypeError:       If parameter 'label' is not callable.
		"""
		if direction is None:
			raise ValueError("Parameter 'direction' is None.")
		elif not isinstance(direction, LayoutDirection):
			ex = TypeError("Parameter 'direction' is not of type 'LayoutDirection'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(direction)}'.")
			raise ex

		if layering is None:
			raise ValueError("Parameter 'layering' is None.")
		elif not isinstance(layering, Layering):
			ex = TypeError("Parameter 'layering' is not of type 'Layering'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(layering)}'.")
			raise ex

		if font is None:
			raise ValueError("Parameter 'font' is None.")
		elif not isinstance(font, Font):
			ex = TypeError("Parameter 'font' is not of type 'Font'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(font)}'.")
			raise ex

		for name, distance in (
			("padding",          padding),
			("vertexSpacing",    vertexSpacing),
			("componentSpacing", componentSpacing)
		):
			if distance is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(distance, (float, int)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(distance)}'.")
				raise ex
			elif distance < 0:
				ex = ValueError(f"Parameter '{name}' is negative.")
				ex.add_note(f"Got value '{distance}'.")
				raise ex

		if layerSpacing is None:
			raise ValueError("Parameter 'layerSpacing' is None.")
		elif not isinstance(layerSpacing, (float, int)):
			ex = TypeError("Parameter 'layerSpacing' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(layerSpacing)}'.")
			raise ex
		elif layerSpacing <= 0:
			ex = ValueError("Parameter 'layerSpacing' isn't positive.")
			ex.add_note(f"Got value '{layerSpacing}'.")
			raise ex

		if label is not None and not callable(label):
			ex = TypeError("Parameter 'label' is not callable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(label)}'.")
			raise ex

		self._direction =        direction
		self._layering =         layering
		self._font =             font
		self._padding =          padding
		self._vertexSpacing =    vertexSpacing
		self._componentSpacing = componentSpacing
		self._layerSpacing =     layerSpacing
		self._label =            label

	@readonly
	def Direction(self) -> LayoutDirection:
		"""
		Read-only property to access the direction, in which the edges point (:attr:`_direction`).

		:returns: The layout direction.
		"""
		return self._direction

	@readonly
	def Layering(self) -> _Layering:
		"""
		Read-only property to access the algorithm assigning the vertices to layers (:attr:`_layering`).

		:returns: The layer assignment.
		"""
		return self._layering

	@readonly
	def Font(self) -> _Font:
		"""
		Read-only property to access the font of the labels (:attr:`_font`).

		:returns: The font.
		"""
		return self._font

	@readonly
	def Padding(self) -> float:
		"""
		Read-only property to access the distance between a label and the border of its box (:attr:`_padding`).

		:returns: The padding.
		"""
		return self._padding

	@readonly
	def VertexSpacing(self) -> float:
		"""
		Read-only property to access the smallest gap between two boxes of a layer (:attr:`_vertexSpacing`).

		:returns: The vertex spacing.
		"""
		return self._vertexSpacing

	@readonly
	def ComponentSpacing(self) -> float:
		"""
		Read-only property to access the gap between two components placed side by side (:attr:`_componentSpacing`).

		:returns: The component spacing.
		"""
		return self._componentSpacing

	@readonly
	def LayerSpacing(self) -> float:
		"""
		Read-only property to access the gap between two layers (:attr:`_layerSpacing`).

		:returns: The layer spacing.
		"""
		return self._layerSpacing

	def Compute(self, graph: BaseGraph, vertices: Nullable[Iterable[Vertex]] = None) -> GraphLayout:
		"""
		Compute the layout of a graph, or of some of its vertices.

		Without parameter ``vertices``, every vertex of the graph or subgraph is laid out. Otherwise, only the given
		vertices are laid out, with the edges between them; an edge to a vertex left out is listed in
		:attr:`GraphLayout.OmittedEdges <pyTooling.Graph.Layout.GraphLayout.OmittedEdges>`. The layout follows the order of
		the graph's vertices, not the order of parameter ``vertices``.

		:param graph:           The graph or subgraph to lay out.
		:param vertices:        Optional, the vertices to lay out. Default: ``None``, every vertex.
		:returns:               The layout.
		:raises ValueError:     If parameter 'graph' is None.
		:raises TypeError:      If parameter 'graph' is not of type :class:`~pyTooling.Graph.BaseGraph`.
		:raises LayoutError:    If parameter 'graph' is a graph with subgraphs, while parameter 'vertices' is None. |br|
		                        Pass the graph's own vertices in parameter 'vertices', or lay out each subgraph.
		:raises TypeError:      If parameter 'vertices' is not iterable.
		:raises TypeError:      If an element of parameter 'vertices' is not of type :class:`~pyTooling.Graph.Vertex`.
		:raises NotInSameGraph: If an element of parameter 'vertices' isn't a vertex of parameter 'graph'.
		:raises TypeError:      If the label function returns no :class:`str`.
		"""
		if graph is None:
			raise ValueError("Parameter 'graph' is None.")
		elif not isinstance(graph, BaseGraph):
			ex = TypeError("Parameter 'graph' is not of type 'BaseGraph'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(graph)}'.")
			raise ex

		if vertices is None:
			if isinstance(graph, Graph) and len(graph._subgraphs) > 0:
				ex = LayoutError("Graph has subgraphs, whose vertices aren't laid out with it.")
				ex.add_note(f"Got {len(graph._subgraphs)} subgraphs.")
				ex.add_note("Pass the graph's own vertices in parameter 'vertices', or lay out each subgraph.")
				raise ex

			vertexList = list(graph.IterateVertices())
		elif not isinstance(vertices, Iterable):
			ex = TypeError("Parameter 'vertices' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(vertices)}'.")
			raise ex
		else:
			subgraph =  graph if isinstance(graph, Subgraph) else None
			selection = set()
			for vertex in vertices:
				if not isinstance(vertex, Vertex):
					ex = TypeError("Element of parameter 'vertices' is not of type 'Vertex'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(vertex)}'.")
					raise ex
				elif vertex._subgraph is not subgraph or (subgraph is None and vertex._graph is not graph):
					ex = NotInSameGraph("Element of parameter 'vertices' isn't a vertex of parameter 'graph'.")
					ex.add_note(f"Got vertex {vertex!r}.")
					raise ex

				selection.add(vertex)

			vertexList = [vertex for vertex in graph.IterateVertices() if vertex in selection]

		index = {vertex: number for number, vertex in enumerate(vertexList)}
		edges:        list[Edge] = []
		omittedEdges: list[Edge] = []
		for vertex in vertexList:
			for edge in vertex._outboundEdges:
				if edge._destination in index:
					edges.append(edge)
				else:
					omittedEdges.append(edge)

			for edge in vertex._inboundEdges:
				if edge._source not in index:
					omittedEdges.append(edge)

		labels =      []
		alongSizes =  []
		acrossSizes = []
		font =        self._font
		horizontal =  self._direction.IsHorizontal
		for vertex in vertexList:
			if self._label is not None:
				label = self._label(vertex)
			elif vertex._value is not None:
				label = str(vertex._value)
			elif vertex._id is not None:
				label = str(vertex._id)
			else:
				label = ""

			if not isinstance(label, str):
				ex = TypeError("Label function returned no 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(label)}' for vertex {vertex!r}.")
				raise ex

			lines =  label.split("\n")
			width =  max(len(line) for line in lines) * font._characterWidth * font._size + 2 * self._padding
			height = font._size * (1 + (len(lines) - 1) * self._LINE_HEIGHT) + 2 * self._padding
			labels.append(label)
			alongSizes.append(height if horizontal else width)
			acrossSizes.append(width if horizontal else height)

		layout = GraphLayout(graph, self._direction, font, omittedEdges)
		if len(vertexList) == 0:
			return layout

		# Components: union-find over the edges, numbered in the order of their first vertex.
		root = list(range(len(vertexList)))

		def find(node: int) -> int:
			"""
			Nested function returning the representative of a vertex' component, shortening the path to it.

			:param node: Index of a vertex.
			:returns:    Index of the representative.
			"""
			while root[node] != node:
				root[node] = root[root[node]]
				node =       root[node]

			return node

		for edge in edges:
			first =  find(index[edge._source])
			second = find(index[edge._destination])
			if first != second:
				root[max(first, second)] = min(first, second)

		components: dict[int, list[int]] = {}
		for node in range(len(vertexList)):
			components.setdefault(find(node), []).append(node)

		componentEdges: dict[int, list[Edge]] = {representative: [] for representative in components}
		for edge in edges:
			componentEdges[find(index[edge._source])].append(edge)

		# Lay out each component in abstract coordinates: 'along' a layer and 'across' the layers.
		alongs:   list[float] = [0.0] * len(vertexList)
		acrosses: list[float] = [0.0] * len(vertexList)
		layerOf:  list[int]   = [0] * len(vertexList)
		orderOf:  list[int]   = [0] * len(vertexList)
		offset =      0.0
		totalAcross = 0.0
		for representative, nodes in components.items():
			alongMin, alongMax, acrossMax = self._LayoutComponent(
				nodes, componentEdges[representative], index, alongSizes, acrossSizes, offset,
				alongs, acrosses, layerOf, orderOf
			)
			offset += alongMax - alongMin + self._componentSpacing
			totalAcross = max(totalAcross, acrossMax)

		# Map the abstract coordinates onto the direction's x and y.
		flipped = self._direction is LayoutDirection.BottomToTop or self._direction is LayoutDirection.RightToLeft

		def transform(along: float, across: float) -> tuple[float, float]:
			"""
			Nested function mapping a point's abstract coordinates onto x and y.

			:param along:  Coordinate along a layer.
			:param across: Coordinate across the layers.
			:returns:      The x- and y-coordinate.
			"""
			if flipped:
				across = totalAcross - across

			if horizontal:
				return across, along

			return along, across

		for node, vertex in enumerate(vertexList):
			x1, y1 = transform(alongs[node] - alongSizes[node] / 2, acrosses[node] - acrossSizes[node] / 2)
			x2, y2 = transform(alongs[node] + alongSizes[node] / 2, acrosses[node] + acrossSizes[node] / 2)
			VertexPlacement(
				vertex,
				labels[node],
				BoundingBox2D(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)),
				layerOf[node],
				orderOf[node],
				parent=layout
			)

		return layout

	def _LayoutComponent(
		self,
		nodes:       list[int],
		edges:       list[Edge],
		index:       dict[Vertex, int],
		alongSizes:  list[float],
		acrossSizes: list[float],
		offset:      float,
		alongs:      list[float],
		acrosses:    list[float],
		layerOf:     list[int],
		orderOf:     list[int]
	) -> tuple[float, float, float]:
		"""
		Lay out one component in abstract coordinates and record the result in the given lists.

		:param nodes:       Indices of the component's vertices, in the graph's order.
		:param edges:       Edges of the component, in the graph's order.
		:param index:       Index of every laid out vertex.
		:param alongSizes:  Size of each box along a layer.
		:param acrossSizes: Size of each box across the layers.
		:param offset:      Coordinate along the layers, where the component starts.
		:param alongs:      Receives the coordinate of each box' center along its layer.
		:param acrosses:    Receives the coordinate of each box' center across the layers.
		:param layerOf:     Receives the layer of each vertex.
		:param orderOf:     Receives the index of each vertex in its layer.
		:returns:           The smallest and largest coordinate along the layers, and the largest one across them.
		"""
		count = len(nodes)
		local = {node: number for number, node in enumerate(nodes)}

		# Edges as pairs of local indices; a self-loop doesn't influence the layers.
		pairs: list[tuple[int, int]] = []
		for edge in edges:
			source =      local[index[edge._source]]
			destination = local[index[edge._destination]]
			if source != destination:
				pairs.append((source, destination))

		sequence = self._BreakCycles(count, pairs)
		rank =     [0] * count
		for number, node in enumerate(sequence):
			rank[node] = number

		oriented = []
		for source, destination in pairs:
			if rank[source] < rank[destination]:
				oriented.append((source, destination))
			else:
				oriented.append((destination, source))

		if self._layering is Layering.NetworkSimplex:
			layer = self._AssignLayersNetworkSimplex(count, sequence, oriented)
		else:
			layer = self._AssignLayersLongestPath(count, sequence, oriented)

		layerCount = 1 + max(layer)
		layers: list[list[int]] = [[] for _ in range(layerCount)]
		for node, nodeLayer in enumerate(layer):
			layers[nodeLayer].append(node)

		sizes = [alongSizes[node] for node in nodes]
		along = self._AssignCoordinates(layers, sizes)

		alongMin = min(along[node] - sizes[node] / 2 for node in range(count))
		alongMax = max(along[node] + sizes[node] / 2 for node in range(count))
		shift =    offset - alongMin

		# Layers across: as thick as their thickest box.
		thickness = [0.0] * layerCount
		for number, node in enumerate(nodes):
			thickness[layer[number]] = max(thickness[layer[number]], acrossSizes[node])

		bandStart = [0.0] * layerCount
		for number in range(1, layerCount):
			bandStart[number] = bandStart[number - 1] + thickness[number - 1] + self._layerSpacing

		for number, node in enumerate(nodes):
			alongs[node] =   along[number] + shift
			acrosses[node] = bandStart[layer[number]] + thickness[layer[number]] / 2
			layerOf[node] =  layer[number]

		for nodeLayer in layers:
			for order, node in enumerate(nodeLayer):
				orderOf[nodes[node]] = order

		return alongMin + shift, alongMax + shift, bandStart[-1] + thickness[-1]

	@staticmethod
	def _BreakCycles(count: int, pairs: list[tuple[int, int]]) -> list[int]:
		"""
		Order the nodes, so that few edges point backwards in the order (greedy heuristic of Eades, Lin and Smyth).

		Sinks go to the end of the order, sources to its front; if neither is left, the node with the largest surplus of
		outbound over inbound edges goes to the front. A directed acyclic graph gets a topological order.

		:param count: Number of nodes.
		:param pairs: Edges as pairs of source and destination; no self-loops.
		:returns:     The nodes in order.
		"""
		successors:   list[list[int]] = [[] for _ in range(count)]
		predecessors: list[list[int]] = [[] for _ in range(count)]
		for source, destination in pairs:
			successors[source].append(destination)
			predecessors[destination].append(source)

		outDegree = [len(nodes) for nodes in successors]
		inDegree =  [len(nodes) for nodes in predecessors]
		removed =   [False] * count
		front: list[int] = []
		back:  list[int] = []
		sinks =   deque(node for node in range(count) if outDegree[node] == 0)
		sources = deque(node for node in range(count) if inDegree[node] == 0 and outDegree[node] > 0)

		def remove(node: int) -> None:
			"""
			Nested function removing a node, and queuing its neighbours, which become sinks or sources.

			:param node: The removed node.
			"""
			removed[node] = True
			for successor in successors[node]:
				if not removed[successor]:
					inDegree[successor] -= 1
					if inDegree[successor] == 0:
						sources.append(successor)

			for predecessor in predecessors[node]:
				if not removed[predecessor]:
					outDegree[predecessor] -= 1
					if outDegree[predecessor] == 0:
						sinks.append(predecessor)

		remaining = count
		while remaining > 0:
			if len(sinks) > 0:
				node = sinks.popleft()
				if not removed[node]:
					back.append(node)
					remove(node)
					remaining -= 1
			elif len(sources) > 0:
				node = sources.popleft()
				if not removed[node]:
					front.append(node)
					remove(node)
					remaining -= 1
			else:
				node = max(
					(node for node in range(count) if not removed[node]),
					key=lambda node: (outDegree[node] - inDegree[node], -node)
				)
				front.append(node)
				remove(node)
				remaining -= 1

		back.reverse()
		return front + back

	def _AssignCoordinates(self, layers: list[list[int]], sizes: list[float]) -> list[float]:
		"""
		Assign each vertex a coordinate along its layer.

		Each layer is packed: its vertices keep the smallest distance to each other, and the layer is centered.

		:param layers: The vertices of each layer, in order.
		:param sizes:  Size of each vertex along its layer.
		:returns:      The coordinate of each vertex' center along its layer.
		"""
		along = [0.0] * len(sizes)
		for layer in layers:
			coordinate = 0.0
			for order, node in enumerate(layer):
				if order > 0:
					coordinate += (sizes[layer[order - 1]] + sizes[node]) / 2 + self._vertexSpacing

				along[node] = coordinate

			center = (along[layer[0]] - sizes[layer[0]] / 2 + along[layer[-1]] + sizes[layer[-1]] / 2) / 2
			for node in layer:
				along[node] -= center

		return along
