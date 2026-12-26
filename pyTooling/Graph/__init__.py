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
# Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
A powerful **graph** data structure for Python.

Graph algorithms using all vertices are provided as methods on the graph instance. Whereas graph algorithms based on a
starting vertex are provided as methods on a vertex.

.. admonition:: Example Graph

	.. mermaid::
		 :caption: A directed graph with backward-edges denoted by dotted vertex relations.

		 %%{init: { "flowchart": { "nodeSpacing": 15, "rankSpacing": 30, "curve": "linear", "useMaxWidth": false } } }%%
		 graph LR
			 A(A); B(B); C(C); D(D); E(E); F(F) ; G(G); H(H); I(I)

			 A --> B --> E
			 G --> F
			 A --> C --> G --> H --> D
			 D -.-> A
			 D & F -.-> B
			 I ---> E --> F --> D

			 classDef node fill:#eee,stroke:#777,font-size:smaller;

.. seealso::

   :mod:`pyTooling.Graph.GraphML`
      |rarr| Writing a graph as a GraphML document.
   :mod:`pyTooling.Tree`
      |rarr| A tree, which is a graph without cycles and with a single root.
   :mod:`pyTooling.StateMachine`
      |rarr| A statemachine, which is a directed graph of states and transitions.
"""
from __future__            import annotations

import heapq
from collections           import deque
from enum                  import Enum
from itertools             import chain
from typing                import Any, TypeVar, Generic, Deque, KeysView, Union, Optional as Nullable, \
                                  Iterator as typing_Iterator, Generator, Iterable, Mapping, Hashable

from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Exceptions  import CycleError as CommonCycleError, DuplicateElementError, NotInSameHierarchyError, \
                                  ToolingException, InternalError as CommonInternalError
from pyTooling.Common      import getFullyQualifiedName
from pyTooling.DataModel   import KeyValuePairsMixin, Predicate
from pyTooling.Tree        import Node


IDType = TypeVar("IDType", bound=Hashable)
"""A type variable for an ID."""

WeightType = TypeVar("WeightType", bound=Union[int, float])
"""A type variable for a weight."""

ValueType = TypeVar("ValueType")
"""A type variable for a value."""

VertexIDType = TypeVar("VertexIDType", bound=Hashable)
"""A type variable for a vertex's ID."""

VertexWeightType = TypeVar("VertexWeightType", bound=Union[int, float])
"""A type variable for a vertex's weight."""

VertexValueType = TypeVar("VertexValueType")
"""A type variable for a vertex's value."""

EdgeIDType = TypeVar("EdgeIDType", bound=Hashable)
"""A type variable for an edge's ID."""

EdgeWeightType = TypeVar("EdgeWeightType", bound=Union[int, float])
"""A type variable for an edge's weight."""

EdgeValueType = TypeVar("EdgeValueType")
"""A type variable for an edge's value."""

EdgeKindType = TypeVar("EdgeKindType", bound=Enum)
"""A type variable for an edge's kind, e.g. :class:`EdgeKind`."""

LinkIDType = TypeVar("LinkIDType", bound=Hashable)
"""A type variable for an link's ID."""

LinkWeightType = TypeVar("LinkWeightType", bound=Union[int, float])
"""A type variable for an link's weight."""

LinkValueType = TypeVar("LinkValueType")
"""A type variable for an link's value."""

LinkKindType = TypeVar("LinkKindType", bound=Enum)
"""A type variable for a link's kind, e.g. :class:`LinkKind`."""


@export
class EdgeKind(Enum):
	"""
	Kind of an edge.

	.. seealso::

	   :meth:`BaseGraph.AnnotateTransitiveEdges`
	      |rarr| Mark every edge as direct or transitive.
	"""
	Default =    0  #: The edge wasn't classified.
	Direct =     1  #: No longer path connects the edge's source with its destination.
	Transitive = 2  #: A longer path connects the edge's source with its destination, so the edge is implied by it.


@export
class LinkKind(Enum):
	"""
	Kind of a link between subgraphs.
	"""
	Default = 0  #: The link wasn't classified.


@export
class GraphError(ToolingException):
	"""Base exception of all exceptions raised by :mod:`pyTooling.Graph`."""


@export
class InternalError(GraphError, CommonInternalError):
	"""
	The exception is raised when a data structure corruption is detected.

	It's a :exc:`pyTooling.Exceptions.InternalError` too, so a caller catches the internal errors of all packages by one
	clause.

	.. danger::

	   This exception should never be raised.

	   If so, please create an issue at GitHub so the data structure corruption can be investigated and fixed. |br|
	   :gh:`⇒ Bug Tracker at GitHub <pyTooling/pyTooling/issues>`
	"""


@export
class NotInSameGraph(GraphError, NotInSameHierarchyError):
	"""The exception is raised when creating an edge between two vertices, but these are not in the same graph."""


@export
class NotInDifferentSubgraphs(GraphError):
	"""
	The exception is raised when creating a link between two vertices, but these are in the same subgraph.

	A link crosses subgraph boundaries. Two vertices within one subgraph are connected by an edge.
	"""


@export
class DuplicateVertexError(GraphError, DuplicateElementError):
	"""The exception is raised when the vertex already exists in the graph."""

	_vertexID: VertexIDType  #: ID of the vertex that already exists in the graph.

	def __init__(self, message: str, /, *, vertexID: VertexIDType) -> None:
		"""
		Initializes the exception with the identifier that is already taken.

		:param message:  The exception's message.
		:param vertexID: The vertex identifier that already exists.
		"""
		super().__init__(message)
		self._vertexID = vertexID

	@readonly
	def VertexID(self) -> VertexIDType:
		"""
		Read-only property to access the identifier that already exists (:attr:`_vertexID`).

		:returns: The duplicate vertex identifier.
		"""
		return self._vertexID


@export
class DuplicateEdgeError(GraphError, DuplicateElementError):
	"""The exception is raised when the edge already exists in the graph."""

	_edgeID: EdgeIDType  #: ID of the edge that already exists in the graph.

	def __init__(self, message: str, /, *, edgeID: EdgeIDType) -> None:
		"""
		Initializes the exception with the identifier that is already taken.

		:param message: The exception's message.
		:param edgeID:  The edge identifier that already exists.
		"""
		super().__init__(message)
		self._edgeID = edgeID

	@readonly
	def EdgeID(self) -> EdgeIDType:
		"""
		Read-only property to access the identifier that already exists (:attr:`_edgeID`).

		:returns: The duplicate edge identifier.
		"""
		return self._edgeID


@export
class DuplicateLinkError(GraphError, DuplicateElementError):
	"""The exception is raised when the link already exists in the graph or subgraph."""

	_linkID: LinkIDType  #: ID of the link that already exists in the graph or subgraph.

	def __init__(self, message: str, /, *, linkID: LinkIDType) -> None:
		"""
		Initializes the exception with the identifier that is already taken.

		:param message: The exception's message.
		:param linkID:  The link identifier that already exists.
		"""
		super().__init__(message)
		self._linkID = linkID

	@readonly
	def LinkID(self) -> LinkIDType:
		"""
		Read-only property to access the identifier that already exists (:attr:`_linkID`).

		:returns: The duplicate link identifier.
		"""
		return self._linkID


@export
class DestinationNotReachable(GraphError):
	"""The exception is raised when a destination vertex is not reachable."""


@export
class NotATreeError(GraphError):
	"""
	The exception is raised when a subgraph is not a tree.

	Either the subgraph has a cycle (backward edge) or links between branches (cross-edge).
	"""


@export
class EdgeNotFoundError(GraphError, LookupError):
	"""
	The exception is raised when no edge matching the given source or destination vertex was found.

	It is a :exc:`LookupError` as well, because the edge is looked up by its vertices; catching
	:exc:`~pyTooling.Graph.GraphError` still catches it.
	"""

	_source:      Vertex  #: Vertex the edge was searched from.
	_destination: Vertex  #: Vertex the edge was searched to.

	def __init__(self, message: str, /, *, source: Vertex, destination: Vertex) -> None:
		"""
		Initializes the exception with the two vertices no edge was found between.

		:param message:     The exception's message.
		:param source:      The vertex the edge was searched from.
		:param destination: The vertex the edge was searched to.
		"""
		super().__init__(message)
		self._source =      source
		self._destination = destination

	@readonly
	def Source(self) -> Vertex:
		"""
		Read-only property to access the vertex the edge was searched from (:attr:`_source`).

		:returns: The source vertex.
		"""
		return self._source

	@readonly
	def Destination(self) -> Vertex:
		"""
		Read-only property to access the vertex the edge was searched to (:attr:`_destination`).

		:returns: The destination vertex.
		"""
		return self._destination


@export
class LinkNotFoundError(GraphError, LookupError):
	"""
	The exception is raised when no link matching the given source or destination vertex was found.

	It is a :exc:`LookupError` as well, because the link is looked up by its vertices; catching
	:exc:`~pyTooling.Graph.GraphError` still catches it.
	"""

	_source:      Vertex  #: Vertex the link was searched from.
	_destination: Vertex  #: Vertex the link was searched to.

	def __init__(self, message: str, /, *, source: Vertex, destination: Vertex) -> None:
		"""
		Initializes the exception with the two vertices no link was found between.

		:param message:     The exception's message.
		:param source:      The vertex the link was searched from.
		:param destination: The vertex the link was searched to.
		"""
		super().__init__(message)
		self._source =      source
		self._destination = destination

	@readonly
	def Source(self) -> Vertex:
		"""
		Read-only property to access the vertex the link was searched from (:attr:`_source`).

		:returns: The source vertex.
		"""
		return self._source

	@readonly
	def Destination(self) -> Vertex:
		"""
		Read-only property to access the vertex the link was searched to (:attr:`_destination`).

		:returns: The destination vertex.
		"""
		return self._destination


@export
class SameGraphError(GraphError):
	"""The exception is raised when a vertex is copied into the graph it already belongs to."""

	_graph: _Graph  #: Graph the vertex belongs to already.

	def __init__(self, message: str, /, *, graph: Graph) -> None:
		"""
		Initializes the exception with the graph the vertex belongs to already.

		:param message: The exception's message.
		:param graph:   The graph the vertex belongs to already.
		"""
		super().__init__(message)
		self._graph = graph

	@readonly
	def Graph(self) -> Graph:
		"""
		Read-only property to access the graph the vertex belongs to already (:attr:`_graph`).

		:returns: The graph.
		"""
		return self._graph


@export
class CycleError(GraphError, CommonCycleError):
	"""The exception is raised when a not permitted cycle is found."""

	_path: Nullable[tuple[Vertex, ...]]  #: Path of vertices ending in the vertex reached a second time.

	def __init__(self, message: str, /, *, path: Nullable[tuple[Vertex, ...]] = None) -> None:
		"""
		Initializes the exception with the path closing the cycle.

		:param message: The exception's message.
		:param path:    Optional, the path of vertices ending in the vertex reached a second time.
		"""
		super().__init__(message)
		self._path = path

	@readonly
	def Path(self) -> Nullable[tuple[Vertex, ...]]:
		"""
		Read-only property to access the path of vertices ending in the vertex reached a second time (:attr:`_path`).

		:returns: A tuple containing the vertices of the path, or ``None``, if it wasn't recorded.
		"""
		return self._path


@export
class Base(KeyValuePairsMixin, metaclass=ExtendedType, slots=True):
	"""
	Base-class for all graph elements, adding a dictionary of arbitrary key-value-pairs to them.

	Every vertex, edge, link, component, view, subgraph and graph can carry meta information this way.
	"""

	def __del__(self) -> None:
		"""
		.. todo:: GRAPH::Base::del Needs documentation.
		"""
		try:
			del self._dict
		except AttributeError:
			pass

	def Delete(self) -> None:
		"""
		Remove this element's attached attributes from internal dictionary.
		"""
		self._dict.clear()


@export
class BaseWithIDValueAndWeight(
	Base,
	Generic[IDType, ValueType, WeightType]
):
	"""
	Base-class for graph elements identified by an ID and carrying a value and a weight - vertices, edges and links.

	All three are optional: an element without an ID is still part of the graph, it just can't be looked up by ID.
	"""

	_id:        Nullable[IDType]      #: Field storing the object's Identifier.
	_value:     Nullable[ValueType]   #: Field storing the object's value of any type.
	_weight:    Nullable[WeightType]  #: Field storing the object's weight.

	def __init__(
		self,
		identifier: Nullable[IDType] = None,
		value: Nullable[ValueType] = None,
		weight: Nullable[WeightType] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initialize a graph element with an optional ID, value and weight.

		:param identifier:    Optional, unique ID.
		:param value:         Optional, value.
		:param weight:        Optional, weight.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		:raises TypeError:    If parameter 'name' is not of type string.
		"""
		super().__init__(keyValuePairs)

		self._id = identifier
		self._value = value
		self._weight = weight

	@readonly
	def ID(self) -> Nullable[IDType]:
		"""
		Read-only property to access the unique ID (:attr:`_id`).

		If no ID was given at creation time, ID returns ``None``.

		:returns: Unique ID, if ID was given at creation time, else ``None``.
		"""
		return self._id

	@property
	def Value(self) -> ValueType:
		"""
		Property to get and set the value (:attr:`_value`).

		:returns: The value.
		"""
		return self._value

	@Value.setter
	def Value(self, value: ValueType) -> None:
		self._value = value

	@property
	def Weight(self) -> Nullable[EdgeWeightType]:
		"""
		Property to get and set the weight (:attr:`_weight`) of an edge.

		:returns: The weight of an edge.
		"""
		return self._weight

	@Weight.setter
	def Weight(self, value: Nullable[EdgeWeightType]) -> None:
		self._weight = value


@export
class BaseWithName(Base):
	"""Base-class for named graph elements like a graph, a subgraph, a view or a component."""

	_name: Nullable[str]  #: Field storing the object's name.

	def __init__(
		self,
		name: Nullable[str] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
	) -> None:
		"""
		Initialize a named graph element with an optional name and optional key-value-pairs.

		:param name:          Optional, name.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		:raises ValueError:   If parameter 'graph' is None.
		:raises TypeError:    If parameter 'graph' is not of type :class:`Graph`.
		"""
		if name is not None and not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		super().__init__(keyValuePairs)

		self._name = name

	@property
	def Name(self) -> Nullable[str]:
		"""
		Property to access the name (:attr:`_name`).

		:returns:          The object's name, or ``None`` if it has none.
		:raises TypeError: If an assigned value is not of type string.
		"""
		return self._name

	@Name.setter
	def Name(self, value: str) -> None:
		if not isinstance(value, str):
			ex = TypeError("Name is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex

		self._name = value


@export
class BaseWithVertices(
	BaseWithName,
	Generic[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	]
):
	"""Base-class for named graph elements owning a set of vertices - a subgraph, a view or a component."""

	_graph:    _Graph[
								VertexIDType, VertexWeightType, VertexValueType,
								EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
								LinkIDType, LinkWeightType, LinkValueType, LinkKindType
							]   #: Field storing a reference to the graph.
	_vertices: set[Vertex[
								VertexIDType, VertexWeightType, VertexValueType,
								EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
								LinkIDType, LinkWeightType, LinkValueType, LinkKindType
							]]  #: Field storing a set of vertices.

	def __init__(
		self,
		graph: Graph,
		name: Nullable[str] = None,
		vertices: Nullable[Iterable[Vertex]] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initialize a named graph element owning a set of vertices, and register it at its graph.

		:param graph:         The reference to the graph.
		:param name:          Optional, name.
		:param vertices:      Optional, list of vertices.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		:raises ValueError:   If parameter 'graph' is None.
		:raises TypeError:    If parameter 'graph' is not of type :class:`Graph`.
		"""
		if graph is None:
			raise ValueError("Parameter 'graph' is None.")
		elif not isinstance(graph, Graph):
			ex = TypeError("Parameter 'graph' is not of type 'Graph'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(graph)}'.")
			raise ex

		super().__init__(name, keyValuePairs)

		self._graph = graph
		self._vertices = set() if vertices is None else set(vertices)

	def __del__(self) -> None:
		"""
		.. todo:: GRAPH::BaseWithVertices::del Needs documentation.
		"""
		try:
			del self._vertices
		except AttributeError:
			pass

		super().__del__()

	@readonly
	def Graph(self) -> Graph:
		"""
		Read-only property to access the graph, this object is associated to (:attr:`_graph`).

		:returns: The graph this object is associated to.
		"""
		return self._graph

	@readonly
	def Vertices(self) -> set[Vertex]:
		"""
		Read-only property to access the vertices in this component (:attr:`_vertices`).

		:returns: The set of vertices in this component.
		"""
		return self._vertices

	@readonly
	def VertexCount(self) -> int:
		"""
		Read-only property to return the number of vertices referenced by this object.

		:returns: The number of vertices this object references.
		"""
		return len(self._vertices)


@export
class Vertex(
	BaseWithIDValueAndWeight[VertexIDType, VertexValueType, VertexWeightType],
	Generic[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	]
):
	"""
	A **vertex** can have a unique ID, a value and attached meta information as key-value-pairs. A vertex has references
	to inbound and outbound edges, thus a graph can be traversed in reverse.
	"""
	_graph:         BaseGraph[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType]  #: Field storing a reference to the graph.
	_subgraph:      Subgraph[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType]   #: Field storing a reference to the subgraph.
	_component:     _Component                                                                                                                                                                    #: Field storing a reference to the component this vertex belongs to.
	_views:         dict[Hashable, View]                                                                                                                                                          #: Field storing the views this vertex is part of, by view name.
	_inboundEdges:  list[Edge[EdgeIDType, EdgeValueType, EdgeWeightType, EdgeKindType]]                                                                                                           #: Field storing a list of inbound edges.
	_outboundEdges: list[Edge[EdgeIDType, EdgeValueType, EdgeWeightType, EdgeKindType]]                                                                                                           #: Field storing a list of outbound edges.
	_inboundLinks:  list[Link[LinkIDType, LinkValueType, LinkWeightType, LinkKindType]]                                                                                                           #: Field storing a list of inbound links.
	_outboundLinks: list[Link[LinkIDType, LinkValueType, LinkWeightType, LinkKindType]]                                                                                                           #: Field storing a list of outbound links.

	def __init__(
		self,
		vertexID: Nullable[VertexIDType] = None,
		value: Nullable[VertexValueType] = None,
		weight: Nullable[VertexWeightType] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		graph: Nullable[Graph] = None,
		subgraph: Nullable[Subgraph] = None
	) -> None:
		"""
		Initialize a vertex and register it at its graph or subgraph.

		:param vertexID:              Optional, ID for the new vertex.
		:param value:                 Optional, value for the new vertex.
		:param weight:                Optional, weight for the new vertex.
		:param keyValuePairs:         Optional, mapping (dictionary) of key-value-pairs.
		:param graph:                 Optional, reference to the graph.
		:param subgraph:              Optional, undocumented
		:raises TypeError:            If parameter 'vertexID' is not of the graph's vertex ID type.
		:raises DuplicateVertexError: If the given vertex ID already exists in this graph or subgraph.
		"""
		if vertexID is not None and not isinstance(vertexID, Hashable):
			ex = TypeError("Parameter 'vertexID' is not of type 'VertexIDType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(vertexID)}'.")
			raise ex

		super().__init__(vertexID, value, weight, keyValuePairs)

		if subgraph is None:
			self._graph = graph if graph is not None else Graph()
			self._subgraph = None
			self._component = Component(self._graph, vertices=(self,))

			if vertexID is None:
				self._graph._verticesWithoutID.append(self)
			elif vertexID not in self._graph._verticesWithID:
				self._graph._verticesWithID[vertexID] = self
			else:
				raise DuplicateVertexError(f"Vertex ID '{vertexID}' already exists in this graph.", vertexID=vertexID)
		else:
			self._graph = subgraph._graph
			self._subgraph = subgraph
			self._component = Component(self._graph, vertices=(self,))

			if vertexID is None:
				subgraph._verticesWithoutID.append(self)
			elif vertexID not in subgraph._verticesWithID:
				subgraph._verticesWithID[vertexID] = self
			else:
				raise DuplicateVertexError(f"Vertex ID '{vertexID}' already exists in this subgraph.", vertexID=vertexID)

		self._views =         {}
		self._inboundEdges =  []
		self._outboundEdges = []
		self._inboundLinks =  []
		self._outboundLinks = []

	def __del__(self) -> None:
		"""
		.. todo:: GRAPH::BaseEdge::del Needs documentation.
		"""
		try:
			del self._views
			del self._inboundEdges
			del self._outboundEdges
			del self._inboundLinks
			del self._outboundLinks
		except AttributeError:
			pass

		super().__del__()

	def Delete(self) -> None:
		"""
		Delete this vertex and every edge and link connected to it.

		The vertex is removed from its graph or subgraph, from its entry and exit points, and from its views; every
		connected edge and link is removed from its other vertex and unregistered from the graph or subgraph it was
		registered on.
		"""
		for edge in self._outboundEdges:
			edge._destination._inboundEdges.remove(edge)
			edge._Unregister()
			edge._Delete()

		for edge in self._inboundEdges:
			edge._source._outboundEdges.remove(edge)
			edge._Unregister()
			edge._Delete()

		for link in self._outboundLinks:
			link._destination._inboundLinks.remove(link)
			link._Unregister()
			link._Delete()

		for link in self._inboundLinks:
			link._source._outboundLinks.remove(link)
			link._Unregister()
			link._Delete()

		# Remove from Graph or Subgraph - a vertex is registered on the subgraph it lives in, otherwise on the graph.
		container = self._graph if self._subgraph is None else self._subgraph
		if self._id is None:
			container._verticesWithoutID.remove(self)
		else:
			del container._verticesWithID[self._id]

		if container._entryPoints is not None and self in container._entryPoints:
			del container._entryPoints[self]

		if container._exitPoints is not None and self in container._exitPoints:
			del container._exitPoints[self]

		# component

		# views
		self._views.clear()
		self._inboundEdges.clear()
		self._outboundEdges.clear()
		self._inboundLinks.clear()
		self._outboundLinks.clear()

		super().Delete()

	@readonly
	def Graph(self) -> Graph:
		"""
		Read-only property to access the graph, this vertex is associated to (:attr:`_graph`).

		:returns: The graph this vertex is associated to.
		"""
		return self._graph

	@readonly
	def Component(self) -> Component:
		"""
		Read-only property to access the component, this vertex is associated to (:attr:`_component`).

		:returns: The component this vertex is associated to.
		"""
		return self._component

	@readonly
	def InboundEdges(self) -> tuple[Edge, ...]:
		"""
		Read-only property to return the inbound edges (:attr:`_inboundEdges`) as a tuple.

		:returns: A tuple containing the inbound edges.
		"""
		return tuple(self._inboundEdges)

	@readonly
	def OutboundEdges(self) -> tuple[Edge, ...]:
		"""
		Read-only property to return the outbound edges (:attr:`_outboundEdges`) as a tuple.

		:returns: A tuple containing the outbound edges.
		"""
		return tuple(self._outboundEdges)

	@readonly
	def InboundLinks(self) -> tuple[Link, ...]:
		"""
		Read-only property to return the inbound links (:attr:`_inboundLinks`) as a tuple.

		:returns: A tuple containing the inbound links.
		"""
		return tuple(self._inboundLinks)

	@readonly
	def OutboundLinks(self) -> tuple[Link, ...]:
		"""
		Read-only property to return the outbound links (:attr:`_outboundLinks`) as a tuple.

		:returns: A tuple containing the outbound links.
		"""
		return tuple(self._outboundLinks)

	@readonly
	def EdgeCount(self) -> int:
		"""
		Read-only property to return the number of all edges (:attr:`_inboundEdges` and :attr:`_outboundEdges`).

		:returns: Number of inbound and outbound edges.
		"""
		return len(self._inboundEdges) + len(self._outboundEdges)

	@readonly
	def InboundEdgeCount(self) -> int:
		"""
		Read-only property to return the number of inbound edges (:attr:`_inboundEdges`).

		:returns: Number of inbound edges.
		"""
		return len(self._inboundEdges)

	@readonly
	def OutboundEdgeCount(self) -> int:
		"""
		Read-only property to return the number of outbound edges (:attr:`_outboundEdges`).

		:returns: Number of outbound edges.
		"""
		return len(self._outboundEdges)

	@readonly
	def LinkCount(self) -> int:
		"""
		Read-only property to return the number of all links (:attr:`_inboundLinks` and :attr:`_outboundLinks`).

		:returns: Number of inbound and outbound links.
		"""
		return len(self._inboundLinks) + len(self._outboundLinks)

	@readonly
	def InboundLinkCount(self) -> int:
		"""
		Read-only property to return the number of inbound links (:attr:`_inboundLinks`).

		:returns: Number of inbound links.
		"""
		return len(self._inboundLinks)

	@readonly
	def OutboundLinkCount(self) -> int:
		"""
		Read-only property to return the number of outbound links (:attr:`_outboundLinks`).

		:returns: Number of outbound links.
		"""
		return len(self._outboundLinks)

	@readonly
	def IsRoot(self) -> bool:
		"""
		Read-only property to check if this vertex is a root vertex in the graph.

		A root has no inbound edges (no predecessor vertices).

		:returns: ``True``, if this vertex is a root.

		.. seealso::

		   :meth:`Vertex.IsLeaf <pyTooling.Graph.Vertex.IsLeaf>`
		      |rarr| Check if a vertex is a leaf vertex in the graph.
		   :meth:`BaseGraph.IterateRoots <pyTooling.Graph.BaseGraph.IterateRoots>`
		      |rarr| Iterate all roots of a graph.
		   :meth:`BaseGraph.IterateLeafs <pyTooling.Graph.BaseGraph.IterateLeafs>`
		      |rarr| Iterate all leafs of a graph.
		"""
		return len(self._inboundEdges) == 0

	@readonly
	def IsLeaf(self) -> bool:
		"""
		Read-only property to check if this vertex is a leaf vertex in the graph.

		A leaf has no outbound edges (no successor vertices).

		:returns: ``True``, if this vertex is a leaf.

		.. seealso::

		   :meth:`Vertex.IsRoot <pyTooling.Graph.Vertex.IsRoot>`
		      |rarr| Check if a vertex is a root vertex in the graph.
		   :meth:`BaseGraph.IterateRoots <pyTooling.Graph.BaseGraph.IterateRoots>`
		      |rarr| Iterate all roots of a graph.
		   :meth:`BaseGraph.IterateLeafs <pyTooling.Graph.BaseGraph.IterateLeafs>`
		      |rarr| Iterate all leafs of a graph.
		"""
		return len(self._outboundEdges) == 0

	@readonly
	def IsEntryPoint(self) -> bool:
		"""
		Read-only property to check if this vertex is an entry point of its graph or subgraph.

		The vertex is looked up in :attr:`BaseGraph.EntryPoints <pyTooling.Graph.BaseGraph.EntryPoints>` of the graph or
		subgraph it belongs to.

		:returns: ``True``, if this vertex is an entry point.

		.. seealso::

		   :attr:`Vertex.IsExitPoint <pyTooling.Graph.Vertex.IsExitPoint>`
		      |rarr| Check if a vertex is an exit point of its graph or subgraph.
		   :attr:`BaseGraph.EntryPoints <pyTooling.Graph.BaseGraph.EntryPoints>`
		      |rarr| Access the entry points of a graph or subgraph.
		"""
		entryPoints = (self._graph if self._subgraph is None else self._subgraph)._entryPoints
		return entryPoints is not None and self in entryPoints

	@readonly
	def IsExitPoint(self) -> bool:
		"""
		Read-only property to check if this vertex is an exit point of its graph or subgraph.

		The vertex is looked up in :attr:`BaseGraph.ExitPoints <pyTooling.Graph.BaseGraph.ExitPoints>` of the graph or
		subgraph it belongs to.

		:returns: ``True``, if this vertex is an exit point.

		.. seealso::

		   :attr:`Vertex.IsEntryPoint <pyTooling.Graph.Vertex.IsEntryPoint>`
		      |rarr| Check if a vertex is an entry point of its graph or subgraph.
		   :attr:`BaseGraph.ExitPoints <pyTooling.Graph.BaseGraph.ExitPoints>`
		      |rarr| Access the exit points of a graph or subgraph.
		"""
		exitPoints = (self._graph if self._subgraph is None else self._subgraph)._exitPoints
		return exitPoints is not None and self in exitPoints

	@readonly
	def Predecessors(self) -> tuple[Vertex, ...]:
		"""
		Read-only property to return the predecessor vertices, the sources of :attr:`_inboundEdges`.

		:returns: A tuple containing the predecessor vertices.
		"""
		return tuple([edge.Source for edge in self._inboundEdges])

	@readonly
	def Successors(self) -> tuple[Vertex, ...]:
		"""
		Read-only property to return the successor vertices, the destinations of :attr:`_outboundEdges`.

		:returns: A tuple containing the successor vertices.
		"""
		return tuple([edge.Destination for edge in self._outboundEdges])

	def EdgeToVertex(
		self,
		vertex: Vertex,
		edgeID: Nullable[EdgeIDType] = None,
		edgeWeight: Nullable[EdgeWeightType] = None,
		edgeValue: Nullable[VertexValueType] = None,
		edgeKind: Enum = EdgeKind.Default,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> Edge:
		"""
		Create an outbound edge from this vertex to the referenced vertex.

		:param vertex:              The vertex to be linked to.
		:param edgeID:              Optional, the edge's optional ID for the new edge object.
		:param edgeWeight:          Optional, the edge's optional weight for the new edge object.
		:param edgeValue:           Optional, the edge's optional value for the new edge object.
		:param edgeKind:            Optional, the kind of the new edge object. Default: :attr:`EdgeKind.Default`.
		:param keyValuePairs:       Optional, mapping (dictionary) of key-value-pairs for the new edge object.
		:returns:                   The edge object linking this vertex and the referenced vertex.
		:raises DuplicateEdgeError: If the given edge ID already exists in this graph or subgraph.
		:raises NotInSameGraph:     If both vertices are not in the same graph or subgraph. |br|
		                            Use :meth:`LinkToVertex` or :meth:`LinkFromVertex` to connect vertices across
		                            subgraph boundaries.

		.. seealso::

		   :meth:`EdgeFromVertex`
		      |rarr| Create an inbound edge from the referenced vertex to this vertex.
		   :meth:`EdgeToNewVertex`
		      |rarr| Create a new vertex and link that vertex by an outbound edge from this vertex.
		   :meth:`EdgeFromNewVertex`
		      |rarr| Create a new vertex and link that vertex by an inbound edge to this vertex.
		   :meth:`LinkToVertex`
		      |rarr| Create an outbound link from this vertex to the referenced vertex.
		   :meth:`LinkFromVertex`
		      |rarr| Create an inbound link from the referenced vertex to this vertex.
		"""
		if self._subgraph is vertex._subgraph:
			edge = Edge(self, vertex, edgeID, edgeValue, edgeWeight, edgeKind, keyValuePairs)

			self._outboundEdges.append(edge)
			vertex._inboundEdges.append(edge)

			if self._subgraph is None:
				# TODO: move into Edge?
				# TODO: keep _graph pointer in edge and then register edge on graph?
				if edgeID is None:
					self._graph._edgesWithoutID.append(edge)
				elif edgeID not in self._graph._edgesWithID:
					self._graph._edgesWithID[edgeID] = edge
				else:
					raise DuplicateEdgeError(f"Edge ID '{edgeID}' already exists in this graph.", edgeID=edgeID)
			else:
				# TODO: keep _graph pointer in edge and then register edge on graph?
				if edgeID is None:
					self._subgraph._edgesWithoutID.append(edge)
				elif edgeID not in self._subgraph._edgesWithID:
					self._subgraph._edgesWithID[edgeID] = edge
				else:
					raise DuplicateEdgeError(f"Edge ID '{edgeID}' already exists in this subgraph.", edgeID=edgeID)
		else:
			ex = NotInSameGraph(f"Vertex {self!r} and vertex {vertex!r} are not in the same graph or subgraph.")
			ex.add_note("An edge can only connect vertices within the same graph or subgraph.")
			ex.add_note("Use LinkToVertex or LinkFromVertex to connect vertices across subgraph boundaries.")
			raise ex

		return edge

	def EdgeFromVertex(
		self,
		vertex: Vertex,
		edgeID: Nullable[EdgeIDType] = None,
		edgeWeight: Nullable[EdgeWeightType] = None,
		edgeValue: Nullable[VertexValueType] = None,
		edgeKind: Enum = EdgeKind.Default,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> Edge:
		"""
		Create an inbound edge from the referenced vertex to this vertex.

		:param vertex:              The vertex to be linked from.
		:param edgeID:              Optional, the edge's optional ID for the new edge object.
		:param edgeWeight:          Optional, the edge's optional weight for the new edge object.
		:param edgeValue:           Optional, the edge's optional value for the new edge object.
		:param edgeKind:            Optional, the kind of the new edge object. Default: :attr:`EdgeKind.Default`.
		:param keyValuePairs:       Optional, mapping (dictionary) of key-value-pairs for the new edge object.
		:returns:                   The edge object linking the referenced vertex and this vertex.
		:raises DuplicateEdgeError: If the given edge ID already exists in this graph or subgraph.
		:raises NotInSameGraph:     If both vertices are not in the same graph or subgraph. |br|
		                            Use :meth:`LinkToVertex` or :meth:`LinkFromVertex` to connect vertices across
		                            subgraph boundaries.

		.. seealso::

		   :meth:`EdgeToVertex`
		      |rarr| Create an outbound edge from this vertex to the referenced vertex.
		   :meth:`EdgeToNewVertex`
		      |rarr| Create a new vertex and link that vertex by an outbound edge from this vertex.
		   :meth:`EdgeFromNewVertex`
		      |rarr| Create a new vertex and link that vertex by an inbound edge to this vertex.
		   :meth:`LinkToVertex`
		      |rarr| Create an outbound link from this vertex to the referenced vertex.
		   :meth:`LinkFromVertex`
		      |rarr| Create an inbound link from the referenced vertex to this vertex.
		"""
		if self._subgraph is vertex._subgraph:
			edge = Edge(vertex, self, edgeID, edgeValue, edgeWeight, edgeKind, keyValuePairs)

			vertex._outboundEdges.append(edge)
			self._inboundEdges.append(edge)

			if self._subgraph is None:
				# TODO: move into Edge?
				# TODO: keep _graph pointer in edge and then register edge on graph?
				if edgeID is None:
					self._graph._edgesWithoutID.append(edge)
				elif edgeID not in self._graph._edgesWithID:
					self._graph._edgesWithID[edgeID] = edge
				else:
					raise DuplicateEdgeError(f"Edge ID '{edgeID}' already exists in this graph.", edgeID=edgeID)
			else:
				# TODO: keep _graph pointer in edge and then register edge on graph?
				if edgeID is None:
					self._subgraph._edgesWithoutID.append(edge)
				elif edgeID not in self._graph._edgesWithID:
					self._subgraph._edgesWithID[edgeID] = edge
				else:
					raise DuplicateEdgeError(f"Edge ID '{edgeID}' already exists in this graph.", edgeID=edgeID)
		else:
			ex = NotInSameGraph(f"Vertex {self!r} and vertex {vertex!r} are not in the same graph or subgraph.")
			ex.add_note("An edge can only connect vertices within the same graph or subgraph.")
			ex.add_note("Use LinkToVertex or LinkFromVertex to connect vertices across subgraph boundaries.")
			raise ex

		return edge

	def EdgeToNewVertex(
		self,
		vertexID: Nullable[VertexIDType] = None,
		vertexValue: Nullable[VertexValueType] = None,
		vertexWeight: Nullable[VertexWeightType] = None,
		vertexKeyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		edgeID: Nullable[EdgeIDType] = None,
		edgeWeight: Nullable[EdgeWeightType] = None,
		edgeValue: Nullable[VertexValueType] = None,
		edgeKind: Enum = EdgeKind.Default,
		edgeKeyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> Edge:
		"""
		Create a new vertex and link that vertex by an outbound edge from this vertex.

		:param vertexID:            Optional, the new vertex' optional ID.
		:param vertexValue:         Optional, the new vertex' optional value.
		:param vertexWeight:        Optional, the new vertex' optional weight.
		:param vertexKeyValuePairs: Optional, mapping (dictionary) of key-value-pairs for the new vertex.
		:param edgeID:              Optional, the edge's optional ID for the new edge object.
		:param edgeWeight:          Optional, the edge's optional weight for the new edge object.
		:param edgeValue:           Optional, the edge's optional value for the new edge object.
		:param edgeKind:            Optional, the kind of the new edge object. Default: :attr:`EdgeKind.Default`.
		:param edgeKeyValuePairs:   Optional, mapping (dictionary) of key-value-pairs for the new edge object.
		:returns:                   The edge object linking this vertex and the created vertex.
		:raises DuplicateEdgeError: If the given edge ID already exists in this graph or subgraph.
		:raises NotInSameGraph:     If both vertices are not in the same graph or subgraph. |br|
		                            Use :meth:`LinkToVertex` or :meth:`LinkFromVertex` to connect vertices across
		                            subgraph boundaries.

		.. seealso::

		   :meth:`EdgeToVertex`
		      |rarr| Create an outbound edge from this vertex to the referenced vertex.
		   :meth:`EdgeFromVertex`
		      |rarr| Create an inbound edge from the referenced vertex to this vertex.
		   :meth:`EdgeFromNewVertex`
		      |rarr| Create a new vertex and link that vertex by an inbound edge to this vertex.
		   :meth:`LinkToVertex`
		      |rarr| Create an outbound link from this vertex to the referenced vertex.
		   :meth:`LinkFromVertex`
		      |rarr| Create an inbound link from the referenced vertex to this vertex.
		"""
		vertex = Vertex(vertexID, vertexValue, vertexWeight, vertexKeyValuePairs, graph=self._graph)  # , component=self._component)

		if self._subgraph is vertex._subgraph:
			edge = Edge(self, vertex, edgeID, edgeValue, edgeWeight, edgeKind, edgeKeyValuePairs)

			self._outboundEdges.append(edge)
			vertex._inboundEdges.append(edge)

			if self._subgraph is None:
				# TODO: move into Edge?
				# TODO: keep _graph pointer in edge and then register edge on graph?
				if edgeID is None:
					self._graph._edgesWithoutID.append(edge)
				elif edgeID not in self._graph._edgesWithID:
					self._graph._edgesWithID[edgeID] = edge
				else:
					raise DuplicateEdgeError(f"Edge ID '{edgeID}' already exists in this graph.", edgeID=edgeID)
			else:
				# TODO: keep _graph pointer in edge and then register edge on graph?
				if edgeID is None:
					self._subgraph._edgesWithoutID.append(edge)
				elif edgeID not in self._graph._edgesWithID:
					self._subgraph._edgesWithID[edgeID] = edge
				else:
					raise DuplicateEdgeError(f"Edge ID '{edgeID}' already exists in this graph.", edgeID=edgeID)
		else:
			ex = NotInSameGraph(f"Vertex {self!r} and vertex {vertex!r} are not in the same graph or subgraph.")
			ex.add_note("An edge can only connect vertices within the same graph or subgraph.")
			ex.add_note("Use LinkToVertex or LinkFromVertex to connect vertices across subgraph boundaries.")
			raise ex

		return edge

	def EdgeFromNewVertex(
		self,
		vertexID: Nullable[VertexIDType] = None,
		vertexValue: Nullable[VertexValueType] = None,
		vertexWeight: Nullable[VertexWeightType] = None,
		vertexKeyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		edgeID: Nullable[EdgeIDType] = None,
		edgeWeight: Nullable[EdgeWeightType] = None,
		edgeValue: Nullable[VertexValueType] = None,
		edgeKind: Enum = EdgeKind.Default,
		edgeKeyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> Edge:
		"""
		Create a new vertex and link that vertex by an inbound edge to this vertex.

		:param vertexID:            Optional, the new vertex' optional ID.
		:param vertexValue:         Optional, the new vertex' optional value.
		:param vertexWeight:        Optional, the new vertex' optional weight.
		:param vertexKeyValuePairs: Optional, mapping (dictionary) of key-value-pairs for the new vertex.
		:param edgeID:              Optional, the edge's optional ID for the new edge object.
		:param edgeWeight:          Optional, the edge's optional weight for the new edge object.
		:param edgeValue:           Optional, the edge's optional value for the new edge object.
		:param edgeKind:            Optional, the kind of the new edge object. Default: :attr:`EdgeKind.Default`.
		:param edgeKeyValuePairs:   Optional, mapping (dictionary) of key-value-pairs for the new edge object.
		:returns:                   The edge object linking this vertex and the created vertex.
		:raises DuplicateEdgeError: If the given edge ID already exists in this graph or subgraph.
		:raises NotInSameGraph:     If both vertices are not in the same graph or subgraph. |br|
		                            Use :meth:`LinkToVertex` or :meth:`LinkFromVertex` to connect vertices across
		                            subgraph boundaries.

		.. seealso::

		   :meth:`EdgeToVertex`
		      |rarr| Create an outbound edge from this vertex to the referenced vertex.
		   :meth:`EdgeFromVertex`
		      |rarr| Create an inbound edge from the referenced vertex to this vertex.
		   :meth:`EdgeToNewVertex`
		      |rarr| Create a new vertex and link that vertex by an outbound edge from this vertex.
		   :meth:`LinkToVertex`
		      |rarr| Create an outbound link from this vertex to the referenced vertex.
		   :meth:`LinkFromVertex`
		      |rarr| Create an inbound link from the referenced vertex to this vertex.
		"""
		vertex = Vertex(vertexID, vertexValue, vertexWeight, vertexKeyValuePairs, graph=self._graph)  # , component=self._component)

		if self._subgraph is vertex._subgraph:
			edge = Edge(vertex, self, edgeID, edgeValue, edgeWeight, edgeKind, edgeKeyValuePairs)

			vertex._outboundEdges.append(edge)
			self._inboundEdges.append(edge)

			if self._subgraph is None:
				# TODO: move into Edge?
				# TODO: keep _graph pointer in edge and then register edge on graph?
				if edgeID is None:
					self._graph._edgesWithoutID.append(edge)
				elif edgeID not in self._graph._edgesWithID:
					self._graph._edgesWithID[edgeID] = edge
				else:
					raise DuplicateEdgeError(f"Edge ID '{edgeID}' already exists in this graph.", edgeID=edgeID)
			else:
				# TODO: keep _graph pointer in edge and then register edge on graph?
				if edgeID is None:
					self._subgraph._edgesWithoutID.append(edge)
				elif edgeID not in self._graph._edgesWithID:
					self._subgraph._edgesWithID[edgeID] = edge
				else:
					raise DuplicateEdgeError(f"Edge ID '{edgeID}' already exists in this graph.", edgeID=edgeID)
		else:
			ex = NotInSameGraph(f"Vertex {self!r} and vertex {vertex!r} are not in the same graph or subgraph.")
			ex.add_note("An edge can only connect vertices within the same graph or subgraph.")
			ex.add_note("Use LinkToVertex or LinkFromVertex to connect vertices across subgraph boundaries.")
			raise ex

		return edge

	def LinkToVertex(
		self,
		vertex: Vertex,
		linkID: Nullable[EdgeIDType] = None,
		linkWeight: Nullable[EdgeWeightType] = None,
		linkValue: Nullable[VertexValueType] = None,
		linkKind: Enum = LinkKind.Default,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> Link:
		"""
		Create an outbound link from this vertex to the referenced vertex.

		A link between two subgraphs is registered on both subgraphs, a link from or to a vertex of the graph itself on the
		graph.

		:param vertex:                   The vertex to be linked to.
		:param linkID:                   Optional, the link's optional ID for the new link object.
		:param linkWeight:               Optional, the link's optional weight for the new link object.
		:param linkValue:                Optional, the link's optional value for the new link object.
		:param linkKind:                 Optional, the kind of the new link object. Default: :attr:`LinkKind.Default`.
		:param keyValuePairs:            Optional, mapping (dictionary) of key-value-pairs for the new link object.
		:returns:                        The link object linking this vertex and the referenced vertex.
		:raises DuplicateLinkError:      If the given link ID already exists in one of the subgraphs, or in the graph for a
		                                 link from or to a vertex of the graph itself.
		:raises NotInDifferentSubgraphs: If both vertices are in the same subgraph - a link connects vertices *across*
		                                 subgraph boundaries. |br|
		                                 Use :meth:`EdgeToVertex` or :meth:`EdgeFromVertex` to connect vertices within
		                                 the same subgraph.

		.. seealso::

		   :meth:`EdgeToVertex`
		      |rarr| Create an outbound edge from this vertex to the referenced vertex.
		   :meth:`EdgeFromVertex`
		      |rarr| Create an inbound edge from the referenced vertex to this vertex.
		   :meth:`EdgeToNewVertex`
		      |rarr| Create a new vertex and link that vertex by an outbound edge from this vertex.
		   :meth:`EdgeFromNewVertex`
		      |rarr| Create a new vertex and link that vertex by an inbound edge to this vertex.
		   :meth:`LinkFromVertex`
		      |rarr| Create an inbound link from the referenced vertex to this vertex.
		"""
		if self._subgraph is vertex._subgraph:
			ex = NotInDifferentSubgraphs(f"Vertex {self!r} and vertex {vertex!r} are in the same subgraph.")
			ex.add_note("A link can only connect vertices across subgraph boundaries.")
			ex.add_note("Use EdgeToVertex or EdgeFromVertex to connect vertices within the same subgraph.")
			raise ex
		else:
			link = Link(self, vertex, linkID, linkValue, linkWeight, linkKind, keyValuePairs)

			if self._subgraph is None or vertex._subgraph is None:
				# TODO: move into Edge?
				# TODO: keep _graph pointer in link and then register link on graph?
				if linkID is None:
					self._graph._linksWithoutID.append(link)
				elif linkID not in self._graph._linksWithID:
					self._graph._linksWithID[linkID] = link
				else:
					raise DuplicateLinkError(f"Link ID '{linkID}' already exists in this graph.", linkID=linkID)
			else:
				# TODO: keep _graph pointer in link and then register link on graph?
				if linkID is None:
					self._subgraph._linksWithoutID.append(link)
					vertex._subgraph._linksWithoutID.append(link)
				elif linkID not in self._subgraph._linksWithID and linkID not in vertex._subgraph._linksWithID:
					self._subgraph._linksWithID[linkID] = link
					vertex._subgraph._linksWithID[linkID] = link
				else:
					raise DuplicateLinkError(f"Link ID '{linkID}' already exists in one of the subgraphs.", linkID=linkID)

			self._outboundLinks.append(link)
			vertex._inboundLinks.append(link)

		return link

	def LinkFromVertex(
		self,
		vertex: Vertex,
		linkID: Nullable[EdgeIDType] = None,
		linkWeight: Nullable[EdgeWeightType] = None,
		linkValue: Nullable[VertexValueType] = None,
		linkKind: Enum = LinkKind.Default,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> Link:
		"""
		Create an inbound link from the referenced vertex to this vertex.

		A link between two subgraphs is registered on both subgraphs, a link from or to a vertex of the graph itself on the
		graph.

		:param vertex:                   The vertex to be linked from.
		:param linkID:                   Optional, the link's optional ID for the new link object.
		:param linkWeight:               Optional, the link's optional weight for the new link object.
		:param linkValue:                Optional, the link's optional value for the new link object.
		:param linkKind:                 Optional, the kind of the new link object. Default: :attr:`LinkKind.Default`.
		:param keyValuePairs:            Optional, mapping (dictionary) of key-value-pairs for the new link object.
		:returns:                        The link object linking the referenced vertex and this vertex.
		:raises DuplicateLinkError:      If the given link ID already exists in one of the subgraphs, or in the graph for a
		                                 link from or to a vertex of the graph itself.
		:raises NotInDifferentSubgraphs: If both vertices are in the same subgraph - a link connects vertices *across*
		                                 subgraph boundaries. |br|
		                                 Use :meth:`EdgeToVertex` or :meth:`EdgeFromVertex` to connect vertices within
		                                 the same subgraph.

		.. seealso::

		   :meth:`EdgeToVertex`
		      |rarr| Create an outbound edge from this vertex to the referenced vertex.
		   :meth:`EdgeFromVertex`
		      |rarr| Create an inbound edge from the referenced vertex to this vertex.
		   :meth:`EdgeToNewVertex`
		      |rarr| Create a new vertex and link that vertex by an outbound edge from this vertex.
		   :meth:`EdgeFromNewVertex`
		      |rarr| Create a new vertex and link that vertex by an inbound edge to this vertex.
		   :meth:`LinkToVertex`
		      |rarr| Create an outbound link from this vertex to the referenced vertex.
		"""
		if self._subgraph is vertex._subgraph:
			ex = NotInDifferentSubgraphs(f"Vertex {self!r} and vertex {vertex!r} are in the same subgraph.")
			ex.add_note("A link can only connect vertices across subgraph boundaries.")
			ex.add_note("Use EdgeToVertex or EdgeFromVertex to connect vertices within the same subgraph.")
			raise ex
		else:
			link = Link(vertex, self, linkID, linkValue, linkWeight, linkKind, keyValuePairs)

			if self._subgraph is None or vertex._subgraph is None:
				# TODO: move into Edge?
				# TODO: keep _graph pointer in link and then register link on graph?
				if linkID is None:
					self._graph._linksWithoutID.append(link)
				elif linkID not in self._graph._linksWithID:
					self._graph._linksWithID[linkID] = link
				else:
					raise DuplicateLinkError(f"Link ID '{linkID}' already exists in this graph.", linkID=linkID)
			else:
				# TODO: keep _graph pointer in link and then register link on graph?
				if linkID is None:
					self._subgraph._linksWithoutID.append(link)
					vertex._subgraph._linksWithoutID.append(link)
				elif linkID not in self._subgraph._linksWithID and linkID not in vertex._subgraph._linksWithID:
					self._subgraph._linksWithID[linkID] = link
					vertex._subgraph._linksWithID[linkID] = link
				else:
					raise DuplicateLinkError(f"Link ID '{linkID}' already exists in one of the subgraphs.", linkID=linkID)

			vertex._outboundLinks.append(link)
			self._inboundLinks.append(link)

		return link

	def HasEdgeToDestination(self, destination: Vertex) -> bool:
		"""
		Check if this vertex is linked to another vertex by any outbound edge.

		:param destination: Destination vertex to check.
		:returns:           ``True``, if the destination vertex is a destination on any outbound edge.

		.. seealso::

		   :meth:`HasEdgeFromSource`
		      |rarr| Check if this vertex is linked to another vertex by any inbound edge.
		   :meth:`HasLinkToDestination`
		      |rarr| Check if this vertex is linked to another vertex by any outbound link.
		   :meth:`HasLinkFromSource`
		      |rarr| Check if this vertex is linked to another vertex by any inbound link.
		"""
		for edge in self._outboundEdges:
			if destination is edge.Destination:
				return True

		return False

	def HasEdgeFromSource(self, source: Vertex) -> bool:
		"""
		Check if this vertex is linked to another vertex by any inbound edge.

		:param source: Source vertex to check.
		:returns:      ``True``, if the source vertex is a source on any inbound edge.

		.. seealso::

		   :meth:`HasEdgeToDestination`
		      |rarr| Check if this vertex is linked to another vertex by any outbound edge.
		   :meth:`HasLinkToDestination`
		      |rarr| Check if this vertex is linked to another vertex by any outbound link.
		   :meth:`HasLinkFromSource`
		      |rarr| Check if this vertex is linked to another vertex by any inbound link.
		"""
		for edge in self._inboundEdges:
			if source is edge.Source:
				return True

		return False

	def HasLinkToDestination(self, destination: Vertex) -> bool:
		"""
		Check if this vertex is linked to another vertex by any outbound link.

		:param destination: Destination vertex to check.
		:returns:           ``True``, if the destination vertex is a destination on any outbound link.

		.. seealso::

		   :meth:`HasEdgeToDestination`
		      |rarr| Check if this vertex is linked to another vertex by any outbound edge.
		   :meth:`HasEdgeFromSource`
		      |rarr| Check if this vertex is linked to another vertex by any inbound edge.
		   :meth:`HasLinkFromSource`
		      |rarr| Check if this vertex is linked to another vertex by any inbound link.
		"""
		for link in self._outboundLinks:
			if destination is link.Destination:
				return True

		return False

	def HasLinkFromSource(self, source: Vertex) -> bool:
		"""
		Check if this vertex is linked to another vertex by any inbound link.

		:param source: Source vertex to check.
		:returns:      ``True``, if the source vertex is a source on any inbound link.

		.. seealso::

		   :meth:`HasEdgeToDestination`
		      |rarr| Check if this vertex is linked to another vertex by any outbound edge.
		   :meth:`HasEdgeFromSource`
		      |rarr| Check if this vertex is linked to another vertex by any inbound edge.
		   :meth:`HasLinkToDestination`
		      |rarr| Check if this vertex is linked to another vertex by any outbound link.
		"""
		for link in self._inboundLinks:
			if source is link.Source:
				return True

		return False

	def DeleteEdgeTo(self, destination: Vertex) -> None:
		"""
		Delete the outbound edge to the given vertex.

		:param destination:        The vertex the edge points to.
		:raises EdgeNotFoundError: If no outbound edge to that vertex exists.
		"""
		for edge in self._outboundEdges:
			if edge._destination is destination:
				break
		else:
			raise EdgeNotFoundError(f"No outbound edge found to '{destination!r}'.", source=self, destination=destination)

		edge.Delete()

	def DeleteEdgeFrom(self, source: Vertex) -> None:
		"""
		Delete the inbound edge from the given vertex.

		:param source:             The vertex the edge comes from.
		:raises EdgeNotFoundError: If no inbound edge from that vertex exists.
		"""
		for edge in self._inboundEdges:
			if edge._source is source:
				break
		else:
			raise EdgeNotFoundError(f"No inbound edge found from '{source!r}'.", source=source, destination=self)

		edge.Delete()

	def DeleteLinkTo(self, destination: Vertex) -> None:
		"""
		Delete the outbound link to the given vertex.

		:param destination:        The vertex the link points to.
		:raises LinkNotFoundError: If no outbound link to that vertex exists.
		"""
		for link in self._outboundLinks:
			if link._destination is destination:
				break
		else:
			raise LinkNotFoundError(f"No outbound link found to '{destination!r}'.", source=self, destination=destination)

		link.Delete()

	def DeleteLinkFrom(self, source: Vertex) -> None:
		"""
		Delete the inbound link from the given vertex.

		:param source:             The vertex the link comes from.
		:raises LinkNotFoundError: If no inbound link from that vertex exists.
		"""
		for link in self._inboundLinks:
			if link._source is source:
				break
		else:
			raise LinkNotFoundError(f"No inbound link found from '{source!r}'.", source=source, destination=self)

		link.Delete()

	def Copy(self, graph: Graph, copyDict: bool = False, linkingKeyToOriginalVertex: Nullable[str] = None, linkingKeyFromOriginalVertex: Nullable[str] = None) -> Vertex:
		"""
		Creates a copy of this vertex in another graph.

		Optionally, the vertex's attached attributes (key-value-pairs) can be copied and a linkage between both vertices
		can be established.

		:param graph:                        The graph, the vertex is created in.
		:param copyDict:                     Optional, if ``True``, copy all attached attributes into the new vertex.
		:param linkingKeyToOriginalVertex:   Optional, if not ``None``, add a key-value-pair using this parameter as key
		                                     from new vertex to the original vertex.
		:param linkingKeyFromOriginalVertex: Optional, if not ``None``, add a key-value-pair using this parameter as key
		                                     from original vertex to the new vertex.
		:returns:                            The newly created vertex.
		:raises SameGraphError:              If source graph and destination graph are the same.
		"""
		if graph is self._graph:
			raise SameGraphError("Graph to copy this vertex to, is the same graph.", graph=graph)

		vertex = Vertex(self._id, self._value, self._weight, graph=graph)
		if copyDict:
			vertex._dict = self._dict.copy()

		if linkingKeyToOriginalVertex is not None:
			vertex._dict[linkingKeyToOriginalVertex] = self

		if linkingKeyFromOriginalVertex is not None:
			self._dict[linkingKeyFromOriginalVertex] = vertex

		return vertex

	def IterateOutboundEdges(self, predicate: Nullable[Predicate[Edge]] = None) -> Generator[Edge, None, None]:
		"""
		Iterate all or selected outbound edges of this vertex.

		If parameter ``predicate`` is not None, the given filter function is used to skip edges in the generator.

		:param predicate: Optional, filter function accepting any edge and returning a boolean.
		:returns:         A generator to iterate all outbound edges.
		"""
		if predicate is None:
			for edge in self._outboundEdges:
				yield edge
		else:
			for edge in self._outboundEdges:
				if predicate(edge):
					yield edge

	def IterateInboundEdges(self, predicate: Nullable[Predicate[Edge]] = None) -> Generator[Edge, None, None]:
		"""
		Iterate all or selected inbound edges of this vertex.

		If parameter ``predicate`` is not None, the given filter function is used to skip edges in the generator.

		:param predicate: Optional, filter function accepting any edge and returning a boolean.
		:returns:         A generator to iterate all inbound edges.
		"""
		if predicate is None:
			for edge in self._inboundEdges:
				yield edge
		else:
			for edge in self._inboundEdges:
				if predicate(edge):
					yield edge

	def IterateOutboundLinks(self, predicate: Nullable[Predicate[Link]] = None) -> Generator[Link, None, None]:
		"""
		Iterate all or selected outbound links of this vertex.

		If parameter ``predicate`` is not None, the given filter function is used to skip links in the generator.

		:param predicate: Optional, filter function accepting any link and returning a boolean.
		:returns:         A generator to iterate all outbound links.
		"""
		if predicate is None:
			for link in self._outboundLinks:
				yield link
		else:
			for link in self._outboundLinks:
				if predicate(link):
					yield link

	def IterateInboundLinks(self, predicate: Nullable[Predicate[Link]] = None) -> Generator[Link, None, None]:
		"""
		Iterate all or selected inbound links of this vertex.

		If parameter ``predicate`` is not None, the given filter function is used to skip links in the generator.

		:param predicate: Optional, filter function accepting any link and returning a boolean.
		:returns:         A generator to iterate all inbound links.
		"""
		if predicate is None:
			for link in self._inboundLinks:
				yield link
		else:
			for link in self._inboundLinks:
				if predicate(link):
					yield link

	def IterateSuccessorVertices(self, predicate: Nullable[Predicate[Edge]] = None) -> Generator[Vertex, None, None]:
		"""
		Iterate all or selected successor vertices of this vertex.

		If parameter ``predicate`` is not None, the given filter function is used to skip successors in the generator.

		:param predicate: Optional, filter function accepting any edge and returning a boolean.
		:returns:         A generator to iterate all successor vertices.
		"""
		if predicate is None:
			for edge in self._outboundEdges:
				yield edge.Destination
		else:
			for edge in self._outboundEdges:
				if predicate(edge):
					yield edge.Destination

	def IteratePredecessorVertices(self, predicate: Nullable[Predicate[Edge]] = None) -> Generator[Vertex, None, None]:
		"""
		Iterate all or selected predecessor vertices of this vertex.

		If parameter ``predicate`` is not None, the given filter function is used to skip predecessors in the generator.

		:param predicate: Optional, filter function accepting any edge and returning a boolean.
		:returns:         A generator to iterate all predecessor vertices.
		"""
		if predicate is None:
			for edge in self._inboundEdges:
				yield edge.Source
		else:
			for edge in self._inboundEdges:
				if predicate(edge):
					yield edge.Source

	def IterateVerticesBFS(self) -> Generator[Vertex, None, None]:
		"""
		A generator to iterate all reachable vertices starting from this node in breadth-first search (BFS) order.

		:returns: A generator to iterate vertices traversed in BFS order.

		.. seealso::

		   :meth:`IterateVerticesDFS`
		      |rarr| Iterate all reachable vertices **depth-first search** order.
		"""
		visited: set[Vertex] = set()
		queue: Deque[Vertex] = deque()

		yield self
		visited.add(self)
		for edge in self._outboundEdges:
			nextVertex = edge.Destination
			if nextVertex is not self:
				queue.appendleft(nextVertex)
				visited.add(nextVertex)

		while queue:
			vertex = queue.pop()
			yield vertex
			for edge in vertex._outboundEdges:
				nextVertex = edge.Destination
				if nextVertex not in visited:
					queue.appendleft(nextVertex)
					visited.add(nextVertex)

	def IterateVerticesDFS(self) -> Generator[Vertex, None, None]:
		"""
		A generator to iterate all reachable vertices starting from this node in depth-first search (DFS) order.

		:returns: A generator to iterate vertices traversed in DFS order.

		.. seealso::

		   :meth:`IterateVerticesBFS`
		      |rarr| Iterate all reachable vertices **breadth-first search** order.

		   Wikipedia - https://en.wikipedia.org/wiki/Depth-first_search
		"""
		visited: set[Vertex] = set()
		stack: list[typing_Iterator[Edge]] = list()

		yield self
		visited.add(self)
		stack.append(iter(self._outboundEdges))

		while True:
			try:
				edge = next(stack[-1])
				nextVertex = edge._destination
				if nextVertex not in visited:
					visited.add(nextVertex)
					yield nextVertex
					if len(nextVertex._outboundEdges) != 0:
						stack.append(iter(nextVertex._outboundEdges))
			except StopIteration:
				stack.pop()

				if len(stack) == 0:
					return

	def IterateAllOutboundPathsAsVertexList(self) -> Generator[tuple[Vertex, ...], None, None]:
		"""
		Iterate all paths starting at this vertex, each as a tuple of vertices.

		The traversal is depth-first and keeps the vertices of the current path in a set, so a cycle is detected
		instead of iterated endlessly. A vertex without outbound edges yields the path containing only itself.

		:returns:           A generator to iterate all paths, each as a tuple containing the vertices from this vertex to a
		                    vertex without outbound edges.
		:raises CycleError: If a cycle is detected while walking a path.
		"""
		if len(self._outboundEdges) == 0:
			yield (self, )
			return

		visited:       set[Vertex] =                 set()
		vertexStack:   list[Vertex] =                list()
		iteratorStack: list[typing_Iterator[Edge]] = list()

		visited.add(self)
		vertexStack.append(self)
		iteratorStack.append(iter(self._outboundEdges))

		while True:
			try:
				edge = next(iteratorStack[-1])
				nextVertex = edge._destination
				if nextVertex in visited:
					ex = CycleError("Loop detected.", path=(*vertexStack, nextVertex))
					ex.add_note("First loop is:")
					for i, vertex in enumerate(vertexStack):
						ex.add_note(f"  {i}: {vertex!r}")
					raise ex

				vertexStack.append(nextVertex)
				if len(nextVertex._outboundEdges) == 0:
					yield tuple(vertexStack)
					vertexStack.pop()
				else:
					iteratorStack.append(iter(nextVertex._outboundEdges))

			except StopIteration:
				vertexStack.pop()
				iteratorStack.pop()

				if len(vertexStack) == 0:
					return

	def ShortestPathToByHops(self, destination: Vertex) -> Generator[Vertex, None, None]:
		"""
		Compute the shortest path (by hops) between this vertex and the destination vertex.

		A generator is return to iterate all vertices along the path including source and destination vertex.

		The search algorithm is breadth-first search (BFS) based. The found solution, if any, is not unique but deterministic
		as long as the graph was not modified (e.g. ordering of edges on vertices).

		:param destination:              The destination vertex to reach.
		:returns:                        A generator to iterate all vertices on the path found between this vertex and the
		                                 destination vertex.
		:raises DestinationNotReachable: If the destination vertex cannot be reached from this vertex.
		"""
		# Trivial case if start is destination
		if self is destination:
			yield self
			return

		# Local struct to create multiple linked-lists forming a paths from current node back to the starting point
		# (actually a tree). Each node holds a reference to the vertex it represents.
		# Hint: slotted classes are faster than '@dataclasses.dataclass'.
		class Node(metaclass=ExtendedType, slots=True):
			"""A node of the search tree: the vertex it represents and its predecessor on the path."""
			parent: Node    #: Predecessor on the path back to the starting point.
			ref:    Vertex  #: The vertex this node represents.

			def __init__(self, parent: Node, ref: Vertex) -> None:
				"""
				Initialize a search tree node.

				:param parent: Predecessor on the path back to the starting point.
				:param ref:    The vertex this node represents.
				"""
				self.parent = parent
				self.ref = ref

			def __str__(self) -> str:
				"""
				Return a string representation of this search tree node.

				:returns: The ID of the vertex this node represents.
				"""
				return f"Vertex: {self.ref.ID}"

		# Initially add all reachable vertices to a queue if vertices to be processed.
		startNode = Node(None, self)
		visited: set[Vertex] = set()
		queue: Deque[Node] = deque()

		# Add starting vertex and all its children to the processing list.
		# If a child is the destination, break immediately else go into 'else' branch and use BFS algorithm.
		visited.add(self)
		for edge in self._outboundEdges:
			nextVertex = edge.Destination
			if nextVertex is destination:
				# Child is destination, so construct the last node for path traversal and break from loop.
				destinationNode = Node(startNode, nextVertex)
				break

			if nextVertex is not self:
				# Ignore backward-edges and side-edges.
				# Here self-edges, because there is only the starting vertex in the list of visited edges.
				visited.add(nextVertex)
				queue.appendleft(Node(startNode, nextVertex))
		else:
			# Process queue until destination is found or no further vertices are reachable.
			while queue:
				node = queue.pop()
				for edge in node.ref._outboundEdges:
					nextVertex = edge.Destination
					# Next reachable vertex is destination, so construct the last node for path traversal and break from loop.
					if nextVertex is destination:
						destinationNode = Node(node, nextVertex)
						break

					# Ignore backward-edges and side-edges.
					if nextVertex not in visited:
						visited.add(nextVertex)
						queue.appendleft(Node(node, nextVertex))
				# Next 3 lines realize a double-break if break was called in inner loop, otherwise continue with outer loop.
				else:
					continue
				break
			else:
				# All reachable vertices have been processed, but destination was not among them.
				raise DestinationNotReachable("Destination is not reachable.")

		# Reverse order of linked list from destinationNode to startNode
		currentNode = destinationNode
		previousNode = destinationNode.parent
		currentNode.parent = None
		while previousNode is not None:
			node = previousNode.parent
			previousNode.parent = currentNode
			currentNode = previousNode
			previousNode = node

		# Scan reversed linked-list and yield referenced vertices
		yield startNode.ref
		node = startNode.parent
		while node is not None:
			yield node.ref
			node = node.parent

	def ShortestPathToByWeight(self, destination: Vertex) -> Generator[Vertex, None, None]:
		"""
		Compute the shortest path (by edge weight) between this vertex and the destination vertex.

		A generator is return to iterate all vertices along the path including source and destination vertex.

		The search algorithm is based on Dijkstra algorithm and using :mod:`heapq`. The found solution, if any, is not
		unique but deterministic as long as the graph was not modified (e.g. ordering of edges on vertices).

		:param destination:              The destination vertex to reach.
		:returns:                        A generator to iterate all vertices on the path found between this vertex and the
		                                 destination vertex, each as a 2-tuple of the vertex and the accumulated weight of
		                                 the edges from this vertex to it.
		:raises DestinationNotReachable: If the destination vertex cannot be reached from this vertex.
		"""
		# Improvements: both-sided Dijkstra (search from start and destination to reduce discovered area.

		# Trivial case if start is destination
		if self is destination:
			yield self
			return

		# Local struct to create multiple-linked lists forming a paths from current node back to the starting point
		# (actually a tree). Each node holds the overall weight from start to current node and a reference to the vertex it
		# represents.
		# Hint: slotted classes are faster than '@dataclasses.dataclass'.
		class Node(metaclass=ExtendedType, slots=True):
			"""A node of the search tree: the vertex, its predecessor, and the accumulated weight to reach it."""
			parent:   Node            #: Predecessor on the path back to the starting point.
			distance: EdgeWeightType  #: Accumulated edge weight from the starting point to this node.
			ref:      Vertex          #: The vertex this node represents.

			def __init__(self, parent: Node, distance: EdgeWeightType, ref: Vertex) -> None:
				"""
				Initialize a search tree node.

				:param parent:   Predecessor on the path back to the starting point.
				:param distance: Accumulated edge weight from the starting point to this node.
				:param ref:      The vertex this node represents.
				"""
				self.parent = parent
				self.distance = distance
				self.ref = ref

			def __lt__(self, other: Any) -> bool:
				"""
				Compare two search tree nodes by their accumulated distance, so they can be kept in a priority queue.

				:param other: Second operand.
				:returns:     ``True``, if this node is closer to the starting point than the second operand.
				"""
				return self.distance < other.distance

			def __str__(self) -> str:
				"""
				Return a string representation of this search tree node.

				:returns: The ID of the vertex this node represents.
				"""
				return f"Vertex: {self.ref.ID}"

		visited: set[Vertex] = set()
		startNode = Node(None, 0, self)
		priorityQueue = [startNode]

		# Add starting vertex and all its children to the processing list.
		# If a child is the destination, break immediately else go into 'else' branch and use Dijkstra algorithm.
		visited.add(self)
		for edge in self._outboundEdges:
			nextVertex = edge.Destination
			# Child is destination, so construct the last node for path traversal and break from loop.
			if nextVertex is destination:
				destinationNode = Node(startNode, edge._weight, nextVertex)
				break

			# Ignore backward-edges and side-edges.
			# Here self-edges, because there is only the starting vertex in the list of visited edges.
			if nextVertex is not self:
				visited.add(nextVertex)
				heapq.heappush(priorityQueue, Node(startNode, edge._weight, nextVertex))
		else:
			# Process priority queue until destination is found or no further vertices are reachable.
			while priorityQueue:
				node = heapq.heappop(priorityQueue)
				for edge in node.ref._outboundEdges:
					nextVertex = edge.Destination
					# Next reachable vertex is destination, so construct the last node for path traversal and break from loop.
					if nextVertex is destination:
						destinationNode = Node(node, node.distance + edge._weight, nextVertex)
						break

					# Ignore backward-edges and side-edges.
					if nextVertex not in visited:
						visited.add(nextVertex)
						heapq.heappush(priorityQueue, Node(node, node.distance + edge._weight, nextVertex))
				# Next 3 lines realize a double-break if break was called in inner loop, otherwise continue with outer loop.
				else:
					continue
				break
			else:
				# All reachable vertices have been processed, but destination was not among them.
				raise DestinationNotReachable("Destination is not reachable.")

		# Reverse order of linked-list from destinationNode to startNode
		currentNode = destinationNode
		previousNode = destinationNode.parent
		currentNode.parent = None
		while previousNode is not None:
			node = previousNode.parent
			previousNode.parent = currentNode
			currentNode = previousNode
			previousNode = node

		# Scan reversed linked-list and yield referenced vertices
		yield startNode.ref, startNode.distance
		node = startNode.parent
		while node is not None:
			yield node.ref, node.distance
			node = node.parent

		# Other possible algorithms:
		# * Bellman-Ford
		# * Floyd-Warshall

	# def PathExistsTo(self, destination: 'Vertex'):
	# 	raise NotImplementedError()
	# 	# DFS
	# 	# Union find
	#
	# def MaximumFlowTo(self, destination: 'Vertex'):
	# 	raise NotImplementedError()
	# 	# Ford-Fulkerson algorithm
	# 	# Edmons-Karp algorithm
	# 	# Dinic's algorithm

	def ConvertToTree(self) -> Node:
		"""
		Converts all reachable vertices from this starting vertex to a tree of :class:`~pyTooling.Tree.Node` instances.

		The tree is traversed using depths-first-search.

		:returns:              Root node of the resulting tree, representing this vertex.
		:raises NotATreeError: If the graph reachable from this vertex is not a tree, because a vertex has more than one
		                       parent.
		"""
		visited: set[Vertex] = set()
		stack: list[tuple[Node, typing_Iterator[Edge]]] = list()

		root = Node(nodeID=self._id, value=self._value)
		root._dict = self._dict.copy()

		visited.add(self)
		stack.append((root, iter(self._outboundEdges)))

		while True:
			try:
				edge = next(stack[-1][1])
				nextVertex = edge._destination
				if nextVertex not in visited:
					node = Node(nextVertex._id, nextVertex._value, parent=stack[-1][0])
					visited.add(nextVertex)
					if len(nextVertex._outboundEdges) != 0:
						stack.append((node, iter(nextVertex._outboundEdges)))
				else:
					raise NotATreeError("The directed subgraph is not a tree.")
					# TODO: compute cycle:
					#       a) branch 1 is described in stack
					#       b) branch 2 can be found by walking from joint to root in the tree
			except StopIteration:
				stack.pop()

				if len(stack) == 0:
					return root

	def __repr__(self) -> str:
		"""
		Returns a detailed string representation of the vertex.

		:returns: The detailed string representation of the vertex.
		"""
		vertexID = value = ""
		sep = ": "
		if self._id is not None:
			vertexID = f"{sep}vertexID='{self._id}'"
			sep = "; "

		if self._value is not None:
			value = f"{sep}value='{self._value}'"

		return f"<vertex{vertexID}{value}>"

	def __str__(self) -> str:
		"""
		Return a string representation of the vertex.

		Order of resolution:

		1. If :attr:`_value` is not None, return the string representation of :attr:`_value`.
		2. If :attr:`_id` is not None, return the string representation of :attr:`_id`.
		3. Else, return :meth:`__repr__`.

		:returns: The resolved string representation of the vertex.
		"""
		if self._value is not None:
			return str(self._value)
		elif self._id is not None:
			return str(self._id)
		else:
			return self.__repr__()


@export
class BaseEdge(
	BaseWithIDValueAndWeight[EdgeIDType, EdgeValueType, EdgeWeightType],
	Generic[EdgeIDType, EdgeValueType, EdgeWeightType, EdgeKindType]
):
	"""
	An **edge** can have a unique ID, a kind, a value, a weight and attached meta information as key-value-pairs. All
	edges are directed.
	"""
	_source:      Vertex        #: Vertex the edge starts at.
	_destination: Vertex        #: Vertex the edge ends at.
	_kind:        EdgeKindType  #: Kind of the edge, e.g. an :class:`EdgeKind` or a :class:`LinkKind` member.

	def __init__(
		self,
		source: Vertex,
		destination: Vertex,
		edgeID: Nullable[EdgeIDType] = None,
		value: Nullable[EdgeValueType] = None,
		weight: Nullable[EdgeWeightType] = None,
		kind: Nullable[EdgeKindType] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initialize an edge between a source and a destination vertex.

		:param source:        The source of the new edge.
		:param destination:   The destination of the new edge.
		:param edgeID:        Optional, unique ID for the new edge.
		:param value:         Optional, value for the new edge.
		:param weight:        Optional, weight for the new edge.
		:param kind:          Optional, the kind of the new edge, a member of an enumeration.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		:raises ValueError:   If parameter 'kind' is None.
		:raises TypeError:    If parameter 'kind' is not an enumeration member.
		"""
		super().__init__(edgeID, value, weight, keyValuePairs)

		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, Enum):
			ex = TypeError("Parameter 'kind' is not an enumeration member.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		self._source = source
		self._destination = destination
		self._kind = kind

		component = source._component
		if component is not destination._component:
			# TODO: should it be divided into with/without ID?
			oldComponent = destination._component
			if len(oldComponent._vertices) > len(component._vertices):
				component, oldComponent = oldComponent, component

			for vertex in oldComponent._vertices:
				vertex._component = component
				component._vertices.add(vertex)
			component._graph._components.remove(oldComponent)
			del oldComponent

	@readonly
	def Source(self) -> Vertex:
		"""
		Read-only property to access the source (:attr:`_source`) of an edge.

		:returns: The source of an edge.
		"""
		return self._source

	@readonly
	def Destination(self) -> Vertex:
		"""
		Read-only property to access the destination (:attr:`_destination`) of an edge.

		:returns: The destination of an edge.
		"""
		return self._destination

	@readonly
	def Kind(self) -> EdgeKindType:
		"""
		Read-only property to access the kind (:attr:`_kind`) of an edge.

		The kind is given when the edge is created - :attr:`EdgeKind.Default` or :attr:`LinkKind.Default`, unless stated
		otherwise.

		:returns: The kind of the edge.
		"""
		return self._kind

	def Reverse(self) -> None:
		"""Reverse the direction of this edge."""
		swap = self._source
		self._source = self._destination
		self._destination = swap


@export
class Edge(
	BaseEdge[EdgeIDType, EdgeValueType, EdgeWeightType, EdgeKindType],
	Generic[EdgeIDType, EdgeValueType, EdgeWeightType, EdgeKindType]
):
	"""
	An **edge** can have a unique ID, a kind, a value, a weight and attached meta information as key-value-pairs. All
	edges are directed.

	The kind of an edge might be modified by graph algorithms like :meth:`BaseGraph.AnnotateTransitiveEdges`.
	"""

	def __init__(
		self,
		source: Vertex,
		destination: Vertex,
		edgeID: Nullable[EdgeIDType] = None,
		value: Nullable[EdgeValueType] = None,
		weight: Nullable[EdgeWeightType] = None,
		kind: Enum = EdgeKind.Default,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initialize an edge between two vertices of the same graph or subgraph.

		:param source:          The source of the new edge.
		:param destination:     The destination of the new edge.
		:param edgeID:          Optional, unique ID for the new edge.
		:param value:           Optional, value for the new edge.
		:param weight:          Optional, weight for the new edge.
		:param kind:            Optional, kind of the new edge - a member of :class:`EdgeKind` or of an enumeration of the
		                        user's own. Default: :attr:`EdgeKind.Default`.
		:param keyValuePairs:   Optional, mapping (dictionary) of key-value-pairs.
		:raises TypeError:      If parameter 'weight' is not of the graph's edge weight type.
		:raises ValueError:     If parameter 'kind' is None.
		:raises TypeError:      If parameter 'kind' is not an enumeration member.
		:raises NotInSameGraph: If source and destination vertex are not in the same graph or subgraph.
		"""
		if not isinstance(source, Vertex):
			ex = TypeError("Parameter 'source' is not of type 'Vertex'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(source)}'.")
			raise ex

		if not isinstance(destination, Vertex):
			ex = TypeError("Parameter 'destination' is not of type 'Vertex'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(destination)}'.")
			raise ex

		if edgeID is not None and not isinstance(edgeID, Hashable):
			ex = TypeError("Parameter 'edgeID' is not of type 'EdgeIDType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(edgeID)}'.")
			raise ex

		# if value is not None and  not isinstance(value, Vertex):
		# 	raise TypeError("Parameter 'value' is not of type 'EdgeValueType'.")
		if weight is not None and not isinstance(weight, (int, float)):
			ex = TypeError("Parameter 'weight' is not of type 'EdgeWeightType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(weight)}'.")
			raise ex

		if source._graph is not destination._graph:
			raise NotInSameGraph("Source vertex and destination vertex are not in same graph.")

		super().__init__(source, destination, edgeID, value, weight, kind, keyValuePairs)

	def Delete(self) -> None:
		"""
		Delete this edge from both of its vertices and from the graph or subgraph it belongs to.
		"""
		# Remove from Source and Destination
		self._source._outboundEdges.remove(self)
		self._destination._inboundEdges.remove(self)

		self._Unregister()
		self._Delete()

	def _Unregister(self) -> None:
		"""
		Remove this edge from the graph or subgraph it was registered on.

		An edge is registered on the subgraph it lives in, otherwise on the graph. Called by :meth:`Delete` and by
		:meth:`Vertex.Delete`, which unlinks the vertices itself.
		"""
		container = self._source._graph if self._source._subgraph is None else self._source._subgraph
		if self._id is None:
			container._edgesWithoutID.remove(self)
		else:
			del container._edgesWithID[self._id]

	def _Delete(self) -> None:
		"""
		Delete the edge's attached attributes, after it was disconnected.
		"""
		super().Delete()

	def Reverse(self) -> None:
		"""Reverse the direction of this edge."""
		self._source._outboundEdges.remove(self)
		self._source._inboundEdges.append(self)
		self._destination._inboundEdges.remove(self)
		self._destination._outboundEdges.append(self)

		super().Reverse()


@export
class Link(
	BaseEdge[LinkIDType, LinkValueType, LinkWeightType, LinkKindType],
	Generic[LinkIDType, LinkValueType, LinkWeightType, LinkKindType]
):
	"""
	A **link** can have a unique ID, a kind, a value, a weight and attached meta information as key-value-pairs. All
	links are directed.
	"""

	def __init__(
		self,
		source: Vertex,
		destination: Vertex,
		linkID: Nullable[LinkIDType] = None,
		value: Nullable[LinkValueType] = None,
		weight: Nullable[LinkWeightType] = None,
		kind: Enum = LinkKind.Default,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initialize a link between two vertices of different subgraphs.

		:param source:          The source of the new link.
		:param destination:     The destination of the new link.
		:param linkID:          Optional, unique ID for the new link.
		:param value:           Optional, value for the new v.
		:param weight:          Optional, weight for the new link.
		:param kind:            Optional, kind of the new link - a member of :class:`LinkKind` or of an enumeration of the
		                        user's own. Default: :attr:`LinkKind.Default`.
		:param keyValuePairs:   Optional, mapping (dictionary) of key-value-pairs.
		:raises TypeError:      If parameter 'weight' is not of the graph's link weight type.
		:raises ValueError:     If parameter 'kind' is None.
		:raises TypeError:      If parameter 'kind' is not an enumeration member.
		:raises NotInSameGraph: If source and destination vertex are in the same subgraph, where an edge is to be used.
		"""
		if not isinstance(source, Vertex):
			ex = TypeError("Parameter 'source' is not of type 'Vertex'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(source)}'.")
			raise ex

		if not isinstance(destination, Vertex):
			ex = TypeError("Parameter 'destination' is not of type 'Vertex'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(destination)}'.")
			raise ex

		if linkID is not None and not isinstance(linkID, Hashable):
			ex = TypeError("Parameter 'linkID' is not of type 'LinkIDType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(linkID)}'.")
			raise ex

		# if value is not None and  not isinstance(value, Vertex):
		# 	raise TypeError("Parameter 'value' is not of type 'EdgeValueType'.")
		if weight is not None and not isinstance(weight, (int, float)):
			ex = TypeError("Parameter 'weight' is not of type 'EdgeWeightType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(weight)}'.")
			raise ex

		if source._graph is not destination._graph:
			raise NotInSameGraph("Source vertex and destination vertex are not in same graph.")

		super().__init__(source, destination, linkID, value, weight, kind, keyValuePairs)

	def Delete(self) -> None:
		"""
		Delete this link from both of its vertices and from the graph and subgraphs it belongs to.
		"""
		self._source._outboundLinks.remove(self)
		self._destination._inboundLinks.remove(self)

		self._Unregister()
		self._Delete()

	def _Unregister(self) -> None:
		"""
		Remove this link from the graph or the subgraphs it was registered on.

		A link between two subgraphs is registered on both subgraphs, a link from or to a vertex of the graph itself on
		the graph. Called by :meth:`Delete` and by :meth:`Vertex.Delete`, which unlinks the vertices itself.
		"""
		if self._source._subgraph is None or self._destination._subgraph is None:
			containers = (self._source._graph, )
		else:
			containers = (self._source._subgraph, self._destination._subgraph)

		for container in containers:
			if self._id is None:
				container._linksWithoutID.remove(self)
			else:
				del container._linksWithID[self._id]

	def _Delete(self) -> None:
		"""
		Delete the link's attached attributes, after it was disconnected.
		"""
		super().Delete()

	def Reverse(self) -> None:
		"""Reverse the direction of this link."""
		self._source._outboundLinks.remove(self)
		self._source._inboundLinks.append(self)
		self._destination._inboundLinks.remove(self)
		self._destination._outboundLinks.append(self)

		super().Reverse()


@export
class BaseGraph(
	BaseWithName,
	Generic[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	]
):
	"""
	.. todo:: GRAPH::BaseGraph Needs documentation.
	"""

	_verticesWithID:    dict[VertexIDType, Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType]]   #: Vertices with an ID, by ID.
	_verticesWithoutID: list[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType]]                 #: Vertices without an ID, in insertion order.
	_edgesWithID:       dict[EdgeIDType, Edge[EdgeIDType, EdgeValueType, EdgeWeightType, EdgeKindType]]                                                                                                                 #: Edges with an ID, by ID.
	_edgesWithoutID:    list[Edge[EdgeIDType, EdgeValueType, EdgeWeightType, EdgeKindType]]                                                                                                                             #: Edges without an ID, in insertion order.
	_linksWithID:       dict[LinkIDType, Link[LinkIDType, LinkValueType, LinkWeightType, LinkKindType]]                                                                                                                 #: Links between subgraphs with an ID, by ID.
	_linksWithoutID:    list[Link[LinkIDType, LinkValueType, LinkWeightType, LinkKindType]]                                                                                                                             #: Links between subgraphs without an ID, in insertion order.
	_entryPoints:       Nullable[dict[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType], None]] #: Entry points as the keys, in their given order, or ``None``, if they aren't known.
	_exitPoints:        Nullable[dict[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType], None]] #: Exit points as the keys, in their given order, or ``None``, if they aren't known.

	def __init__(
		self,
		name: Nullable[str] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
		#, vertices: Nullable[Iterable[Vertex]] = None) -> None:
	) -> None:
		"""
		.. todo:: GRAPH::BaseGraph::init Needs documentation.

		:param name:          Optional, name of the graph.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		"""
		super().__init__(name, keyValuePairs)

		self._verticesWithoutID = []
		self._verticesWithID =    {}
		self._edgesWithoutID =    []
		self._edgesWithID =       {}
		self._linksWithoutID =    []
		self._linksWithID =       {}
		self._entryPoints =       None
		self._exitPoints =        None

	def __del__(self) -> None:
		"""
		.. todo:: GRAPH::BaseGraph::del Needs documentation.
		"""
		try:
			del self._verticesWithoutID
			del self._verticesWithID
			del self._edgesWithoutID
			del self._edgesWithID
			del self._linksWithoutID
			del self._linksWithID
			del self._entryPoints
			del self._exitPoints
		except AttributeError:
			pass

		super().__del__()

	@readonly
	def VertexCount(self) -> int:
		"""Read-only property to return the number of vertices in this graph.

		:returns: The number of vertices in this graph."""
		return len(self._verticesWithoutID) + len(self._verticesWithID)

	@readonly
	def EdgeCount(self) -> int:
		"""Read-only property to return the number of edges in this graph.

		:returns: The number of edges in this graph."""
		return len(self._edgesWithoutID) + len(self._edgesWithID)

	@readonly
	def LinkCount(self) -> int:
		"""Read-only property to return the number of links in this graph.

		:returns: The number of links in this graph."""
		return len(self._linksWithoutID) + len(self._linksWithID)

	@property
	def EntryPoints(self) -> Nullable[KeysView[Vertex]]:
		"""
		Property to access the entry points of this graph (:attr:`_entryPoints`).

		An *entry point* is a vertex, where the graph starts, like a state machine's start state or a control flow graph's
		entry block. Unlike a root (:attr:`Vertex.IsRoot <pyTooling.Graph.Vertex.IsRoot>`), an entry point may have
		inbound edges, and a graph may have several.

		An assigned iterable is stored in its order; ``None`` means the entry points aren't known. The property returns a
		read-only view in that order: an assignment is the only way to change the entry points.
		:attr:`Vertex.IsEntryPoint <pyTooling.Graph.Vertex.IsEntryPoint>` looks a vertex up in it, and
		:meth:`Vertex.Delete <pyTooling.Graph.Vertex.Delete>` removes a deleted vertex from it. A vertex of a subgraph is
		an entry point of that subgraph.

		:returns:               View of the entry points, or ``None``, if they aren't known.
		:raises TypeError:      If an assigned value is not iterable.
		:raises ValueError:     If an element of an assigned iterable is None.
		:raises TypeError:      If an element of an assigned iterable is not of type :class:`Vertex`.
		:raises NotInSameGraph: If an element of an assigned iterable is not a vertex of this graph or subgraph.
		:raises ValueError:     If an element of an assigned iterable is given twice.
		"""
		return None if self._entryPoints is None else self._entryPoints.keys()

	@EntryPoints.setter
	def EntryPoints(self, entryPoints: Nullable[Iterable[Vertex]]) -> None:
		if entryPoints is None:
			self._entryPoints = None
		elif not isinstance(entryPoints, Iterable):
			ex = TypeError("Parameter 'entryPoints' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(entryPoints)}'.")
			raise ex
		else:
			vertices = {}
			for vertex in entryPoints:
				if vertex is None:
					raise ValueError("An element of parameter 'entryPoints' is None.")
				elif not isinstance(vertex, Vertex):
					ex = TypeError("An element of parameter 'entryPoints' is not of type 'Vertex'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(vertex)}'.")
					raise ex
				elif (vertex._graph if vertex._subgraph is None else vertex._subgraph) is not self:
					ex = NotInSameGraph(f"Vertex {vertex!r} is not in this graph or subgraph.")
					ex.add_note("A vertex of a subgraph is an entry point of its subgraph.")
					raise ex from ValueError("An element of parameter 'entryPoints' is not in this graph or subgraph.")
				elif vertex in vertices:
					ex = ValueError("An element of parameter 'entryPoints' is given twice.")
					ex.add_note(f"Got vertex {vertex!r}.")
					raise ex

				vertices[vertex] = None

			self._entryPoints = vertices

	@property
	def ExitPoints(self) -> Nullable[KeysView[Vertex]]:
		"""
		Property to access the exit points of this graph (:attr:`_exitPoints`).

		An *exit point* is a vertex, where the graph ends, like a state machine's final state or a control flow graph's
		exit block. Unlike a leaf (:attr:`Vertex.IsLeaf <pyTooling.Graph.Vertex.IsLeaf>`), an exit point may have outbound
		edges, and a graph may have several.

		An assigned iterable is stored in its order; ``None`` means the exit points aren't known. The property returns a
		read-only view in that order: an assignment is the only way to change the exit points.
		:attr:`Vertex.IsExitPoint <pyTooling.Graph.Vertex.IsExitPoint>` looks a vertex up in it, and
		:meth:`Vertex.Delete <pyTooling.Graph.Vertex.Delete>` removes a deleted vertex from it. A vertex of a subgraph is
		an exit point of that subgraph.

		:returns:               View of the exit points, or ``None``, if they aren't known.
		:raises TypeError:      If an assigned value is not iterable.
		:raises ValueError:     If an element of an assigned iterable is None.
		:raises TypeError:      If an element of an assigned iterable is not of type :class:`Vertex`.
		:raises NotInSameGraph: If an element of an assigned iterable is not a vertex of this graph or subgraph.
		:raises ValueError:     If an element of an assigned iterable is given twice.
		"""
		return None if self._exitPoints is None else self._exitPoints.keys()

	@ExitPoints.setter
	def ExitPoints(self, exitPoints: Nullable[Iterable[Vertex]]) -> None:
		if exitPoints is None:
			self._exitPoints = None
		elif not isinstance(exitPoints, Iterable):
			ex = TypeError("Parameter 'exitPoints' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(exitPoints)}'.")
			raise ex
		else:
			vertices = {}
			for vertex in exitPoints:
				if vertex is None:
					raise ValueError("An element of parameter 'exitPoints' is None.")
				elif not isinstance(vertex, Vertex):
					ex = TypeError("An element of parameter 'exitPoints' is not of type 'Vertex'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(vertex)}'.")
					raise ex
				elif (vertex._graph if vertex._subgraph is None else vertex._subgraph) is not self:
					ex = NotInSameGraph(f"Vertex {vertex!r} is not in this graph or subgraph.")
					ex.add_note("A vertex of a subgraph is an exit point of its subgraph.")
					raise ex from ValueError("An element of parameter 'exitPoints' is not in this graph or subgraph.")
				elif vertex in vertices:
					ex = ValueError("An element of parameter 'exitPoints' is given twice.")
					ex.add_note(f"Got vertex {vertex!r}.")
					raise ex

				vertices[vertex] = None

			self._exitPoints = vertices

	def IterateVertices(self, predicate: Nullable[Predicate[Vertex]] = None) -> Generator[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType], None, None]:
		"""
		Iterate all or selected vertices of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip vertices in the generator.

		:param predicate: Optional, filter function accepting any vertex and returning a boolean.
		:returns:         A generator to iterate all vertices.
		"""
		if predicate is None:
			yield from self._verticesWithoutID
			yield from self._verticesWithID.values()

		else:
			for vertex in self._verticesWithoutID:
				if predicate(vertex):
					yield vertex

			for vertex in self._verticesWithID.values():
				if predicate(vertex):
					yield vertex

	def IterateRoots(self, predicate: Nullable[Predicate[Vertex]] = None) -> Generator[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType], None, None]:
		"""
		Iterate all or selected roots (vertices without inbound edges / without predecessors) of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip vertices in the generator.

		:param predicate: Optional, filter function accepting any vertex and returning a boolean.
		:returns:         A generator to iterate all vertices without inbound edges.

		.. seealso::

		   :meth:`BaseGraph.IterateLeafs <pyTooling.Graph.BaseGraph.IterateLeafs>`
		      |rarr| Iterate leafs of a graph.
		   :meth:`Vertex.IsRoot <pyTooling.Graph.Vertex.IsRoot>`
		      |rarr| Check if a vertex is a root vertex in the graph.
		   :meth:`Vertex.IsLeaf <pyTooling.Graph.Vertex.IsLeaf>`
		      |rarr| Check if a vertex is a leaf vertex in the graph.
		"""
		if predicate is None:
			for vertex in self._verticesWithoutID:
				if len(vertex._inboundEdges) == 0:
					yield vertex

			for vertex in self._verticesWithID.values():
				if len(vertex._inboundEdges) == 0:
					yield vertex
		else:
			for vertex in self._verticesWithoutID:
				if len(vertex._inboundEdges) == 0 and predicate(vertex):
					yield vertex

			for vertex in self._verticesWithID.values():
				if len(vertex._inboundEdges) == 0 and predicate(vertex):
					yield vertex

	def IterateLeafs(self, predicate: Nullable[Predicate[Vertex]] = None) -> Generator[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType], None, None]:
		"""
		Iterate all or selected leafs (vertices without outbound edges / without successors) of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip vertices in the generator.

		:param predicate: Optional, filter function accepting any vertex and returning a boolean.
		:returns:         A generator to iterate all vertices without outbound edges.

		.. seealso::

		   :meth:`BaseGraph.IterateRoots <pyTooling.Graph.BaseGraph.IterateRoots>`
		      |rarr| Iterate roots of a graph.
		   :meth:`Vertex.IsRoot <pyTooling.Graph.Vertex.IsRoot>`
		      |rarr| Check if a vertex is a root vertex in the graph.
		   :meth:`Vertex.IsLeaf <pyTooling.Graph.Vertex.IsLeaf>`
		      |rarr| Check if a vertex is a leaf vertex in the graph.
		"""
		if predicate is None:
			for vertex in self._verticesWithoutID:
				if len(vertex._outboundEdges) == 0:
					yield vertex

			for vertex in self._verticesWithID.values():
				if len(vertex._outboundEdges) == 0:
					yield vertex
		else:
			for vertex in self._verticesWithoutID:
				if len(vertex._outboundEdges) == 0 and predicate(vertex):
					yield vertex

			for vertex in self._verticesWithID.values():
				if len(vertex._outboundEdges) == 0 and predicate(vertex):
					yield vertex

	# def IterateBFS(self, predicate: Nullable[Predicate[Vertex]] = None) -> Generator[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType], None, None]:
	# 	raise NotImplementedError()
	#
	# def IterateDFS(self, predicate: Nullable[Predicate[Vertex]] = None) -> Generator[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType], None, None]:
	# 	raise NotImplementedError()

	def IterateTopologically(self, predicate: Nullable[Predicate[Vertex]] = None) -> Generator[Vertex[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType], None, None]:
		"""
		Iterate all or selected vertices in topological order.

		A vertex is yielded after every destination of its outbound edges, so the vertices without outbound edges come
		first. An edge points the way control flows or jobs execute, so the order is the reverse execution order: a control
		flow graph yields its exit first.

		If parameter ``predicate`` is not None, the given filter function is used to skip vertices in the generator.

		:param predicate:      Optional, filter function accepting any vertex and returning a boolean.
		:returns:              A generator to iterate all vertices in topological order.
		:raises CycleError:    If the graph contains a cycle, so no topological order exists. |br|
		                       Its :attr:`~pyTooling.Graph.CycleError.Path` is one of the cycles: it starts and ends at the
		                       same vertex.
		:raises InternalError: If the algorithm's internal state became inconsistent.

		.. seealso::

		   :meth:`IterateStronglyConnectedComponents`
		      |rarr| Iterate the strongly connected components in the same direction, also of a graph with cycles.
		"""
		# Handle trivial case if graph is empty
		if self.VertexCount == 0:
			return

		outboundEdgeCounts = {}
		leafVertices = []

		for vertex in self._verticesWithoutID:
			if (count := len(vertex._outboundEdges)) == 0:
				leafVertices.append(vertex)
			else:
				outboundEdgeCounts[vertex] = count

		for vertex in self._verticesWithID.values():
			if (count := len(vertex._outboundEdges)) == 0:
				leafVertices.append(vertex)
			else:
				outboundEdgeCounts[vertex] = count

		def findCycle() -> tuple[Vertex, ...]:
			"""
			Nested function following the edges between the remaining vertices, until a vertex is reached again.

			:returns: A tuple containing the vertices of a cycle, starting and ending at the same vertex.
			"""
			path: dict[Vertex, int] = {}
			vertex = next(vertex for vertex, count in outboundEdgeCounts.items() if count > 0)
			while vertex not in path:
				path[vertex] = len(path)
				vertex =       next(
					edge._destination for edge in vertex._outboundEdges if outboundEdgeCounts.get(edge._destination, 0) > 0
				)

			return (*tuple(path)[path[vertex]:], vertex)

		def formatCycle(path: tuple[Vertex, ...]) -> str:
			"""
			Nested function formatting a cycle for a note.

			A cycle of more than 10 vertices is shortened to its first 10 vertices and its number of vertices.

			:param path: The vertices of the cycle, starting and ending at the same vertex.
			:returns:    The cycle as text.
			"""
			vertexCount = len(path) - 1
			if vertexCount <= 10:
				return " -> ".join(repr(vertex) for vertex in path)

			return f"{' -> '.join(repr(vertex) for vertex in path[:10])} -> ... ({vertexCount} vertices)"

		if not leafVertices:
			ex = CycleError("Graph has no leafs. Thus, no topological sorting exists.", path=findCycle())
			ex.add_note(f"Cycle: {formatCycle(ex._path)}")
			raise ex

		overallCount = len(outboundEdgeCounts) + len(leafVertices)

		def removeVertex(vertex: Vertex):
			"""
			Nested function removing a vertex from the counting, and queuing the vertices that became leafs.

			:param vertex: The vertex that was just yielded.
			"""
			nonlocal overallCount
			overallCount -= 1
			for inboundEdge in vertex._inboundEdges:
				sourceVertex = inboundEdge.Source
				count = outboundEdgeCounts[sourceVertex] - 1
				outboundEdgeCounts[sourceVertex] = count
				if count == 0:
					leafVertices.append(sourceVertex)

		if predicate is None:
			for vertex in leafVertices:
				yield vertex

				removeVertex(vertex)
		else:
			for vertex in leafVertices:
				if predicate(vertex):
					yield vertex

				removeVertex(vertex)

		if overallCount == 0:
			return
		elif overallCount > 0:
			ex = CycleError("Graph has remaining vertices. Thus, the graph has at least one cycle.", path=findCycle())
			ex.add_note(f"Cycle: {formatCycle(ex._path)}")
			raise ex

		raise InternalError("Graph data structure is corrupted.")  # pragma: no cover

	def IterateEdges(self, predicate: Nullable[Predicate[Edge]] = None) -> Generator[Edge[EdgeIDType, EdgeValueType, EdgeWeightType, EdgeKindType], None, None]:
		"""
		Iterate all or selected edges of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip edges in the generator.

		:param predicate: Optional, filter function accepting any edge and returning a boolean.
		:returns:         A generator to iterate all edges.
		"""
		if predicate is None:
			yield from self._edgesWithoutID
			yield from self._edgesWithID.values()

		else:
			for edge in self._edgesWithoutID:
				if predicate(edge):
					yield edge

			for edge in self._edgesWithID.values():
				if predicate(edge):
					yield edge

	def IterateLinks(self, predicate: Nullable[Predicate[Link]] = None) -> Generator[Link[LinkIDType, LinkValueType, LinkWeightType, LinkKindType], None, None]:
		"""
		Iterate all or selected links of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip links in the generator.

		:param predicate: Optional, filter function accepting any link and returning a boolean.
		:returns:         A generator to iterate all links.
		"""
		if predicate is None:
			yield from self._linksWithoutID
			yield from self._linksWithID.values()

		else:
			for link in self._linksWithoutID:
				if predicate(link):
					yield link

			for link in self._linksWithID.values():
				if predicate(link):
					yield link

	def ReverseEdges(self, predicate: Nullable[Predicate[Edge]] = None) -> None:
		"""
		Reverse all or selected edges of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip edges.

		:param predicate: Optional, filter function accepting any edge and returning a boolean.
		"""
		if predicate is None:
			for edge in self._edgesWithoutID:
				swap = edge._source
				edge._source = edge._destination
				edge._destination = swap

			for edge in self._edgesWithID.values():
				swap = edge._source
				edge._source = edge._destination
				edge._destination = swap

			for vertex in self._verticesWithoutID:
				swap = vertex._inboundEdges
				vertex._inboundEdges = vertex._outboundEdges
				vertex._outboundEdges = swap

			for vertex in self._verticesWithID.values():
				swap = vertex._inboundEdges
				vertex._inboundEdges = vertex._outboundEdges
				vertex._outboundEdges = swap
		else:
			for edge in self._edgesWithoutID:
				if predicate(edge):
					edge.Reverse()

			for edge in self._edgesWithID.values():
				if predicate(edge):
					edge.Reverse()

	def ReverseLinks(self, predicate: Nullable[Predicate[Link]] = None) -> None:
		"""
		Reverse all or selected links of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip links.

		:param predicate: Optional, filter function accepting any link and returning a boolean.
		"""
		if predicate is None:
			for link in self._linksWithoutID:
				swap = link._source
				link._source = link._destination
				link._destination = swap

			for link in self._linksWithID.values():
				swap = link._source
				link._source = link._destination
				link._destination = swap

			for vertex in self._verticesWithoutID:
				swap = vertex._inboundLinks
				vertex._inboundLinks = vertex._outboundLinks
				vertex._outboundLinks = swap

			for vertex in self._verticesWithID.values():
				swap = vertex._inboundLinks
				vertex._inboundLinks = vertex._outboundLinks
				vertex._outboundLinks = swap
		else:
			for link in self._linksWithoutID:
				if predicate(link):
					link.Reverse()

			for link in self._linksWithID.values():
				if predicate(link):
					link.Reverse()

	def RemoveEdges(self, predicate: Nullable[Predicate[Edge]] = None) -> None:
		"""
		Remove all or selected edges of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip edges.

		:param predicate: Optional, filter function accepting any edge and returning a boolean.
		"""
		if predicate is None:
			for edge in self._edgesWithoutID:
				edge._Delete()

			for edge in self._edgesWithID.values():
				edge._Delete()

			self._edgesWithoutID = []
			self._edgesWithID = {}

			for vertex in self._verticesWithoutID:
				vertex._inboundEdges = []
				vertex._outboundEdges = []

			for vertex in self._verticesWithID.values():
				vertex._inboundEdges = []
				vertex._outboundEdges = []

		else:
			delEdges = [edge for edge in self._edgesWithID.values() if predicate(edge)]
			for edge in delEdges:
				del self._edgesWithID[edge._id]

				edge._source._outboundEdges.remove(edge)
				edge._destination._inboundEdges.remove(edge)
				edge._Delete()

			for edge in self._edgesWithoutID:
				if predicate(edge):
					self._edgesWithoutID.remove(edge)

					edge._source._outboundEdges.remove(edge)
					edge._destination._inboundEdges.remove(edge)
					edge._Delete()

	def RemoveLinks(self, predicate: Nullable[Predicate[Link]] = None) -> None:
		"""
		Remove all or selected links of a graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip links.

		:param predicate: Optional, filter function accepting any link and returning a boolean.
		"""
		if predicate is None:
			for link in self._linksWithoutID:
				link._Delete()

			for link in self._linksWithID.values():
				link._Delete()

			self._linksWithoutID = []
			self._linksWithID = {}

			for vertex in self._verticesWithoutID:
				vertex._inboundLinks = []
				vertex._outboundLinks = []

			for vertex in self._verticesWithID.values():
				vertex._inboundLinks = []
				vertex._outboundLinks = []

		else:
			delLinks = [link for link in self._linksWithID.values() if predicate(link)]
			for link in delLinks:
				del self._linksWithID[link._id]

				link._source._outboundLinks.remove(link)
				link._destination._inboundLinks.remove(link)
				link._Delete()

			for link in self._linksWithoutID:
				if predicate(link):
					self._linksWithoutID.remove(link)

					link._source._outboundLinks.remove(link)
					link._destination._inboundLinks.remove(link)
					link._Delete()

	def _DeleteElements(self) -> None:
		"""
		Delete the vertices, edges and links registered on this graph or subgraph, their attached attributes, and the entry
		and exit points.

		Called by :meth:`Graph.Delete`, which deletes the subgraphs, views and components itself.
		"""
		self.RemoveEdges()
		self.RemoveLinks()

		for vertex in self._verticesWithoutID:
			vertex._views = {}
			vertex._dict.clear()

		for vertex in self._verticesWithID.values():
			vertex._views = {}
			vertex._dict.clear()

		self._verticesWithoutID = []
		self._verticesWithID =    {}
		self._entryPoints =       None
		self._exitPoints =        None

	def HasCycle(self) -> bool:
		"""
		Check if the graph contains at least one cycle.

		The graph is traversed depth-first from every unvisited vertex; a vertex reached again while it is still on the
		current path closes a cycle.

		:returns:              ``True``, if the graph contains a cycle.
		:raises InternalError: If the graph's data structure is corrupted.

		.. seealso::

		   :meth:`IterateStronglyConnectedComponents`
		      |rarr| Iterate the strongly connected components: the vertices of a cycle are in one component.
		"""
		# IsAcyclic ?

		# Handle trivial case if graph is empty
		if len(self._verticesWithID) + len(self._verticesWithoutID) == 0:
			return False

		outboundEdgeCounts = {}
		leafVertices = []

		for vertex in self._verticesWithoutID:
			if (count := len(vertex._outboundEdges)) == 0:
				leafVertices.append(vertex)
			else:
				outboundEdgeCounts[vertex] = count

		for vertex in self._verticesWithID.values():
			if (count := len(vertex._outboundEdges)) == 0:
				leafVertices.append(vertex)
			else:
				outboundEdgeCounts[vertex] = count

		# If there are no leafs, then each vertex has at least one inbound and one outbound edges. Thus, there is a cycle.
		if not leafVertices:
			return True

		overallCount = len(outboundEdgeCounts) + len(leafVertices)

		for vertex in leafVertices:
			overallCount -= 1
			for inboundEdge in vertex._inboundEdges:
				sourceVertex = inboundEdge.Source
				count = outboundEdgeCounts[sourceVertex] - 1
				outboundEdgeCounts[sourceVertex] = count
				if count == 0:
					leafVertices.append(sourceVertex)

		# If all vertices were processed, no cycle exists.
		if overallCount == 0:
			return False
		# If there are remaining vertices, then a cycle exists.
		elif overallCount > 0:
			return True

		raise InternalError("Graph data structure is corrupted.")  # pragma: no cover

	def IterateStronglyConnectedComponents(
		self,
		vertexPredicate: Nullable[Predicate[Vertex]] = None,
		edgePredicate: Nullable[Predicate[Edge]] = None
	) -> Generator[tuple[Vertex, ...], None, None]:
		"""
		Iterate the strongly connected components of the graph, or of a selected part of it.

		Two vertices are in the same *strongly connected* component, if each of them is reachable from the other one along
		the edges' direction. Thus, the vertices of a cycle are in one component, and every other vertex is a component of
		its own. In contrast, a :class:`Component` is a *weakly* connected component: its vertices are connected regardless
		of the direction of edges and links.

		**Order of the components:** A component is yielded after every other component its outbound edges lead to, so the
		components without outbound edges to other components come first. That's the direction of
		:meth:`IterateTopologically`: if an edge points to a dependency, dependencies come first; the roots come last. The
		components of a graph without cycles are single vertices in a topological order. Unlike
		:meth:`IterateTopologically`, this method also orders a graph with cycles.

		**Order of the vertices:** The vertices of a component are in the order of :meth:`IterateVertices`: vertices without
		an ID, then vertices with an ID, both in insertion order. The same graph always yields the same sequence.

		If parameter ``vertexPredicate`` is not None, the given filter function is used to skip vertices and the edges from
		and to these vertices. If parameter ``edgePredicate`` is not None, the given filter function is used to skip edges;
		their vertices are still iterated. Links are never followed.

		All vertices and edges are read before the first component is yielded, so the graph can be modified while iterating.
		The components are computed by Nuutila's variant of Tarjan's algorithm, without recursion and in linear time.

		:param vertexPredicate: Optional, filter function accepting any vertex and returning a boolean.
		:param edgePredicate:   Optional, filter function accepting any edge and returning a boolean.
		:returns:               A generator to iterate all strongly connected components, each a tuple of vertices.

		.. seealso::

		   :meth:`IsStronglyConnected`
		      |rarr| Check if all vertices of the graph are in one strongly connected component.
		   :meth:`HasCycle`
		      |rarr| Check if the graph contains at least one cycle.
		   :meth:`IterateTopologically`
		      |rarr| Iterate all or selected vertices of a graph without cycles in topological order.
		   :class:`Component`
		      |rarr| A weakly connected component of a graph.

		.. rubric:: References

		* R. Tarjan: *Depth-First Search and Linear Graph Algorithms*. SIAM Journal on Computing 1 (2), 1972, pp. 146-160,
		  :doi:`10.1137/0201010`.
		* E. Nuutila, E. Soisalon-Soininen: *On finding the strongly connected components in a directed graph*. Information
		  Processing Letters 49 (1), 1994, pp. 9-14, :doi:`10.1016/0020-0190(94)90047-7`.
		"""
		vertices =    tuple(self.IterateVertices(vertexPredicate))
		vertexCount = len(vertices)
		positions =   {vertex: position for position, vertex in enumerate(vertices)}

		# From here on, a vertex is represented by its position.
		if edgePredicate is None:
			successors = [[
				positions[edge._destination] for edge in vertex._outboundEdges
				if edge._destination in positions
			] for vertex in vertices]
		else:
			successors = [[
				positions[edge._destination] for edge in vertex._outboundEdges
				if edge._destination in positions and edgePredicate(edge)
			] for vertex in vertices]

		visitedCount = 0
		indices =      [-1] * vertexCount  # Order of visiting the vertices; -1: not visited.
		lowLinks =     [-1] * vertexCount  # Lowest index known to be reachable; vertexCount: component was yielded.
		pending =      []                  # Finished vertices of components, which aren't complete.

		for root in range(vertexCount):
			if indices[root] != -1:
				continue

			indices[root] = lowLinks[root] = visitedCount
			visitedCount += 1
			path =      [root]
			iterators = [iter(successors[root])]
			while len(path) > 0:
				current = path[-1]
				for successor in iterators[-1]:
					if indices[successor] == -1:
						indices[successor] = lowLinks[successor] = visitedCount
						visitedCount += 1
						path.append(successor)
						iterators.append(iter(successors[successor]))
						break
					elif lowLinks[successor] < lowLinks[current]:
						lowLinks[current] = lowLinks[successor]
				else:
					path.pop()
					iterators.pop()

					# An earlier vertex on the path is reachable, so its component isn't complete.
					if lowLinks[current] < indices[current]:
						pending.append(current)
						if lowLinks[current] < lowLinks[path[-1]]:
							lowLinks[path[-1]] = lowLinks[current]
						continue

					component = [current]
					while len(pending) > 0 and indices[pending[-1]] > indices[current]:
						component.append(pending.pop())

					for position in component:
						lowLinks[position] = vertexCount

					component.sort()
					yield tuple([vertices[position] for position in component])

	def IsStronglyConnected(self) -> bool:
		"""
		Check if every vertex of the graph is reachable from every other vertex along the edges' direction.

		Then all vertices are in one strongly connected component. A graph with a single vertex is strongly connected, an
		empty graph isn't: it has no component.

		:returns: ``True``, if the graph has exactly one strongly connected component.

		.. seealso::

		   :meth:`IterateStronglyConnectedComponents`
		      |rarr| Iterate the strongly connected components of the graph.
		"""
		# Handle trivial case if graph is empty
		if (vertexCount := self.VertexCount) == 0:
			return False

		return len(next(self.IterateStronglyConnectedComponents())) == vertexCount

	def IterateTransitiveEdges(self) -> Generator[Edge, None, None]:
		"""
		Iterate the edges a longer path already implies.

		An edge from ``A`` to ``C`` is implied, if ``C`` is also reachable from ``A`` through another vertex, e.g. by the
		edges ``A → B`` and ``B → C``. A second edge between the same two vertices is implied by the first. Removing every
		implied edge leaves the graph's *transitive reduction*: every vertex stays reachable from every vertex it was
		reachable from before, by the fewest edges. See :meth:`RemoveTransitiveEdges`.

		Only the edges of this graph are taken into account, not its links, and for a :class:`Graph` not the vertices of
		its subgraphs. A :class:`Subgraph` is reduced by calling the method on it.

		An edge is yielded as soon as it is found, and may be removed while iterating. In a graph with a cycle, edges of its
		acyclic part may be yielded before :exc:`CycleError` is raised.

		:returns:           A generator to iterate the implied edges.
		:raises CycleError: If the graph contains a cycle, which has no unique transitive reduction.

		.. seealso::

		   :meth:`IterateTransitiveEdgesWithPath`
		      |rarr| Iterate the edges a longer path already implies, each with that path.
		   :meth:`RemoveTransitiveEdges`
		      |rarr| Remove the edges a longer path already implies.
		   :meth:`IterateTopologically`
		      |rarr| Iterate all or selected vertices in topological order.
		"""
		if self.VertexCount == 0:
			return

		descendants: dict[Vertex, set[Vertex]] = {}

		# A vertex is yielded after every vertex it has an edge to, so its successors' descendants are known already.
		for vertex in self.IterateTopologically():
			successors =    set()
			indirect =      set()
			outboundEdges = tuple(vertex._outboundEdges)
			for edge in outboundEdges:
				indirect |= descendants[edge._destination]

			for edge in outboundEdges:
				if edge._destination in indirect or edge._destination in successors:
					yield edge
				else:
					successors.add(edge._destination)

			descendants[vertex] = successors | indirect

	def IterateTransitiveEdgesWithPath(self) -> Generator[tuple[Edge, tuple[Vertex, ...]], None, None]:
		"""
		Iterate the edges a longer path already implies, each with that path.

		The edges are those :meth:`IterateTransitiveEdges` yields. An edge's path is a tuple of vertices from its source to
		its destination along direct edges, e.g. ``(A, B, C)`` for the edge ``A → C``. An edge is yielded as soon as it is
		found, and may be removed while iterating.

		:returns:           A generator to iterate the implied edges, each as a 2-tuple of the edge and its path, a tuple
		                    containing the vertices from the edge's source to its destination.
		:raises CycleError: If the graph contains a cycle, which has no unique transitive reduction.

		.. seealso::

		   :meth:`IterateTransitiveEdges`
		      |rarr| Iterate the edges a longer path already implies.
		"""
		if self.VertexCount == 0:
			return

		# For every vertex, the vertices reachable from it are mapped to the direct successor they are reached through.
		reachable: dict[Vertex, dict[Vertex, Vertex]] = {}

		for vertex in self.IterateTopologically():
			outboundEdges = tuple(vertex._outboundEdges)
			indirect =      set()
			for edge in outboundEdges:
				indirect.update(reachable[edge._destination])

			successors =      []
			transitiveEdges = []
			for edge in outboundEdges:
				if edge._destination in indirect or edge._destination in successors:
					transitiveEdges.append(edge)
				else:
					successors.append(edge._destination)

			via = {}
			for successor in successors:
				via.setdefault(successor, successor)
				for descendant in reachable[successor]:
					via.setdefault(descendant, successor)
			reachable[vertex] = via

			for edge in transitiveEdges:
				path =    [vertex]
				current = vertex
				while current is not edge._destination:
					current = reachable[current][edge._destination]
					path.append(current)

				yield edge, tuple(path)

	def RemoveTransitiveEdges(self) -> None:
		"""
		Remove the edges a longer path already implies, which leaves the graph's *transitive reduction*.

		Reachability is preserved: every vertex stays reachable from every vertex it was reachable from before. The edges
		removed are those :meth:`IterateTransitiveEdges` yields. A graph with a cycle is left unchanged.

		:raises CycleError: If the graph contains a cycle, which has no unique transitive reduction.

		.. seealso::

		   :meth:`IterateTransitiveEdges`
		      |rarr| Iterate the edges a longer path already implies.
		"""
		if self.HasCycle():
			raise CycleError("Graph has a cycle. Thus, no unique transitive reduction exists.")

		for edge in self.IterateTransitiveEdges():
			edge.Delete()

	def AnnotateTransitiveEdges(
		self,
		directKind: Enum = EdgeKind.Direct,
		transitiveKind: Enum = EdgeKind.Transitive,
		keyName: Nullable[str] = None
	) -> None:
		"""
		Mark every edge as direct or transitive, and optionally record the path implying a transitive edge.

		The edges marked transitive are those :meth:`IterateTransitiveEdges` yields; every other edge is marked direct.
		Nothing is removed, so the graph keeps every dependency and a consumer can still tell the implied ones apart. A
		graph with a cycle is left unchanged.

		If parameter ``keyName`` is given, a transitive edge gets the path implying it as a key-value-pair: a tuple of
		vertices from the edge's source to its destination along direct edges, e.g. ``(A, B, C)`` for ``A → C``. A direct
		edge's pair of that key is removed. ``"transitive.path"`` is a suggested key.

		:param directKind:     Optional, the kind a direct edge gets - a member of :class:`EdgeKind` or of an enumeration
		                       of the user's own. Default: :attr:`EdgeKind.Direct`.
		:param transitiveKind: Optional, the kind a transitive edge gets. Default: :attr:`EdgeKind.Transitive`.
		:param keyName:        Optional, the key the path of a transitive edge is stored as. Default: ``None``, no path is
		                       computed.
		:raises ValueError:    If parameter 'directKind' is None.
		:raises TypeError:     If parameter 'directKind' is not an enumeration member.
		:raises ValueError:    If parameter 'transitiveKind' is None.
		:raises TypeError:     If parameter 'transitiveKind' is not an enumeration member.
		:raises TypeError:     If parameter 'keyName' is not a string.
		:raises CycleError:    If the graph contains a cycle, which has no unique transitive reduction.

		.. seealso::

		   :meth:`RemoveTransitiveEdges`
		      |rarr| Remove the edges a longer path already implies.
		"""
		for name, kind in (("directKind", directKind), ("transitiveKind", transitiveKind)):
			if kind is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(kind, Enum):
				ex = TypeError(f"Parameter '{name}' is not an enumeration member.")
				ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
				raise ex

		if self.HasCycle():
			raise CycleError("Graph has a cycle. Thus, no unique transitive reduction exists.")

		if keyName is None:
			for edge in (*self._edgesWithoutID, *self._edgesWithID.values()):
				edge._kind = directKind

			for edge in self.IterateTransitiveEdges():
				edge._kind = transitiveKind
		elif not isinstance(keyName, str):
			ex = TypeError("Parameter 'keyName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(keyName)}'.")
			raise ex
		else:
			for edge in (*self._edgesWithoutID, *self._edgesWithID.values()):
				edge._kind = directKind
				edge._dict.pop(keyName, None)

			for edge, path in self.IterateTransitiveEdgesWithPath():
				edge._kind =          transitiveKind
				edge._dict[keyName] = path


@export
class Subgraph(
	BaseGraph[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	],
	Generic[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	]
):
	"""
	.. todo:: GRAPH::Subgraph Needs documentation.
	"""

	_graph:    _Graph  #: Reference to the graph this subgraph is part of.

	def __init__(
		self,
		graph: Graph,
		name: Nullable[str] = None,
		# vertices: Nullable[Iterable[Vertex]] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initialize a subgraph and register it at its graph.

		:param graph:         The reference to the graph.
		:param name:          Optional, name of the new sub-graph.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		:raises ValueError:   If parameter 'graph' is None.
		:raises TypeError:    If parameter 'graph' is not of type :class:`Graph`.
		"""
		if graph is None:
			raise ValueError("Parameter 'graph' is None.")
		elif not isinstance(graph, Graph):
			ex = TypeError("Parameter 'graph' is not of type 'Graph'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(graph)}'.")
			raise ex

		super().__init__(name, keyValuePairs)

		graph._subgraphs.add(self)

		self._graph = graph

	def __del__(self) -> None:
		"""
		.. todo:: GRAPH::Subgraph::del Needs documentation.
		"""
		super().__del__()

	@readonly
	def Graph(self) -> Graph:
		"""
		Read-only property to access the graph, this subgraph is associated to (:attr:`_graph`).

		:returns: The graph this subgraph is associated to.
		"""
		return self._graph

	def __str__(self) -> str:
		"""
		Return a string representation of this subgraph.

		:returns: The subgraph's name, or ``"Unnamed subgraph"`` if it has none.
		"""
		return self._name if self._name is not None else "Unnamed subgraph"


@export
class View(
	BaseWithVertices[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	],
	Generic[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	]
):
	"""
	.. todo:: GRAPH::View Needs documentation.
	"""

	def __init__(
		self,
		graph: Graph,
		name: Nullable[str] = None,
		vertices: Nullable[Iterable[Vertex]] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		.. todo:: GRAPH::View::init Needs documentation.

		:param graph:         The reference to the graph.
		:param name:          Optional, name of the new view.
		:param vertices:      Optional, list of vertices in the new view.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		"""
		super().__init__(graph, name, vertices, keyValuePairs)

		graph._views.add(self)

	def __del__(self) -> None:
		"""
		.. todo:: GRAPH::View::del Needs documentation.
		"""
		super().__del__()

	def __str__(self) -> str:
		"""
		Return a string representation of this view.

		:returns: The view's name, or ``"Unnamed view"`` if it has none.
		"""
		return self._name if self._name is not None else "Unnamed view"


@export
class Component(
	BaseWithVertices[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	],
	Generic[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	]
):
	"""
	A *weakly connected* component of a graph.

	Its vertices are connected with each other by edges and links, regardless of their direction. The graph maintains its
	components: a new vertex is a component of its own, and a new edge or link between two components merges them.

	.. seealso::

	   :meth:`BaseGraph.IterateStronglyConnectedComponents`
	      |rarr| Iterate the *strongly connected* components: vertices reaching each other along the edges' direction.
	"""

	def __init__(
		self,
		graph: Graph,
		name: Nullable[str] = None,
		vertices: Nullable[Iterable[Vertex]] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		Initialize a component of a graph and register it at that graph.

		:param graph:         The reference to the graph.
		:param name:          Optional, name of the new component.
		:param vertices:      Optional, list of vertices in the new component.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		"""
		super().__init__(graph, name, vertices, keyValuePairs)

		graph._components.add(self)

	def __del__(self) -> None:
		"""
		.. todo:: GRAPH::Component::del Needs documentation.
		"""
		super().__del__()

	def __str__(self) -> str:
		"""
		Return a string representation of this component.

		:returns: The component's name, or ``"Unnamed component"`` if it has none.
		"""
		return self._name if self._name is not None else "Unnamed component"


@export
class Graph(
	BaseGraph[
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	],
	Generic[
		
		
		VertexIDType, VertexWeightType, VertexValueType,
		EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType,
		LinkIDType, LinkWeightType, LinkValueType, LinkKindType
	]
):
	"""
	A **graph** data structure is represented by an instance of :class:`~pyTooling.Graph.Graph` holding references to
	all nodes. Nodes are instances of :class:`~pyTooling.Graph.Vertex` classes and directed links between nodes are
	made of :class:`~pyTooling.Graph.Edge` instances. A graph can have attached meta information as key-value-pairs.
	"""
	_subgraphs:         set[Subgraph[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType]]   #: Subgraphs of this graph.
	_views:             set[View[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType]]       #: Views defined on this graph.
	_components:        set[Component[VertexIDType, VertexWeightType, VertexValueType, EdgeIDType, EdgeWeightType, EdgeValueType, EdgeKindType, LinkIDType, LinkWeightType, LinkValueType, LinkKindType]]  #: Connected components of this graph.

	def __init__(
		self,
		name: Nullable[str] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None
	) -> None:
		"""
		.. todo:: GRAPH::Graph::init Needs documentation.

		:param name:          Optional, name of the new graph.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.#
		"""
		super().__init__(name, keyValuePairs)

		self._subgraphs = set()
		self._views = set()
		self._components = set()

	def __del__(self) -> None:
		"""
		.. todo:: GRAPH::Graph::del Needs documentation.
		"""
		try:
			del self._subgraphs
			del self._views
			del self._components
		except AttributeError:
			pass

		super().__del__()

	@readonly
	def Subgraphs(self) -> set[Subgraph]:
		"""Read-only property to access the subgraphs in this graph (:attr:`_subgraphs`).

		:returns: The set of subgraphs in this graph."""
		return self._subgraphs

	@readonly
	def Views(self) -> set[View]:
		"""Read-only property to access the views in this graph (:attr:`_views`).

		:returns: The set of views in this graph."""
		return self._views

	@readonly
	def Components(self) -> set[Component]:
		"""Read-only property to access the components in this graph (:attr:`_components`).

		:returns: The set of components in this graph."""
		return self._components

	@readonly
	def SubgraphCount(self) -> int:
		"""Read-only property to return the number of subgraphs in this graph.

		:returns: The number of subgraphs in this graph."""
		return len(self._subgraphs)

	@readonly
	def ViewCount(self) -> int:
		"""Read-only property to return the number of views in this graph.

		:returns: The number of views in this graph."""
		return len(self._views)

	@readonly
	def ComponentCount(self) -> int:
		"""Read-only property to return the number of components in this graph.

		:returns: The number of components in this graph."""
		return len(self._components)

	def Delete(self) -> None:
		"""
		Delete all subgraphs, views, components, vertices, edges and links of this graph.

		Afterwards, the graph is empty: no vertex has an edge or a link, no subgraph, view or component lists a vertex, no
		graph or subgraph has entry or exit points, and every element's attached attributes are removed, the graph's own
		too. The graph can be filled again.

		.. seealso::

		   :ref:`Deleting a graph <STRUCT/Graph/Delete>`
		      |rarr| Reference cycles in a graph and Python's garbage collector.
		   :meth:`Vertex.Delete <pyTooling.Graph.Vertex.Delete>`
		      |rarr| Delete a single vertex with its edges and links.
		"""
		for subgraph in self._subgraphs:
			subgraph._DeleteElements()
			subgraph._dict.clear()

		for view in self._views:
			view._vertices = set()
			view._dict.clear()

		for component in self._components:
			component._vertices = set()
			component._dict.clear()

		self._DeleteElements()

		self._subgraphs =  set()
		self._views =      set()
		self._components = set()

		super().Delete()

	def ContainsVertexByID(self, vertexID: Nullable[VertexIDType]) -> bool:
		"""
		Check if a vertex with the given ID exists in this graph.

		:param vertexID: ID to look for, or ``None`` for a vertex without an ID.
		:returns:        ``True``, if such a vertex exists.
		"""
		if vertexID is None:
			return len(self._verticesWithoutID) >= 1
		else:
			return vertexID in self._verticesWithID

	def ContainsVertexByValue(self, value: Nullable[VertexValueType]) -> bool:
		"""
		Check if a vertex carrying the given value exists in this graph.

		:param value: Value to look for.
		:returns:     ``True``, if such a vertex exists.
		"""
		return any(vertex._value == value for vertex in chain(self._verticesWithoutID, self._verticesWithID.values()))

	def GetVertexByID(self, vertexID: Nullable[VertexIDType]) -> Vertex:
		"""
		Return the vertex with the given ID.

		A vertex created without an ID can be looked up with ``None``, provided it is the only such vertex.

		:param vertexID:  ID of the vertex to return, or ``None`` for the vertex without an ID.
		:returns:         The vertex with that ID.
		:raises KeyError: If no vertex has that ID, or if more than one vertex matches ``None``.
		"""
		if vertexID is None:
			if (l := len(self._verticesWithoutID)) == 1:
				return self._verticesWithoutID[0]
			elif l == 0:
				raise KeyError("Found no vertex with ID `None`.")
			else:
				raise KeyError("Found multiple vertices with ID `None`.")
		else:
			return self._verticesWithID[vertexID]

	def GetVertexByValue(self, value: Nullable[VertexValueType]) -> Vertex:
		"""
		Return the vertex carrying the given value.

		:param value:     Value of the vertex to return.
		:returns:         The vertex with that value.
		:raises KeyError: If no vertex carries that value, or if more than one vertex does.
		"""
		# FIXME: optimize: iterate only until first item is found and check for a second to produce error
		vertices = [
			vertex for vertex in (*self._verticesWithoutID, *self._verticesWithID.values()) if vertex._value == value
		]
		if (l := len(vertices)) == 1:
			return vertices[0]
		elif l == 0:
			raise KeyError(f"Found no vertex with Value == `{value}`.")
		else:
			raise KeyError(f"Found multiple vertices with Value == `{value}`.")

	def CopyGraph(self) -> Graph:
		"""
		Create a copy of this graph.

		:returns:                    A new graph with copies of this graph's vertices and edges.
		:raises NotImplementedError: Copying a whole graph is not implemented yet.
		"""
		raise NotImplementedError()

	def CopyVertices(self, predicate: Nullable[Predicate[Vertex]] = None, copyGraphDict: bool = True, copyVertexDict: bool = True) -> Graph:
		"""
		Create a new graph and copy all or selected vertices of the original graph.

		If parameter ``predicate`` is not None, the given filter function is used to skip vertices. The copies of entry and
		exit points are the new graph's entry and exit points, in the same order.

		:param predicate:      Optional, filter function accepting any vertex and returning a boolean.
		:param copyGraphDict:  Optional, if ``True``, copy all graph attached attributes into the new graph.
		:param copyVertexDict: Optional, if ``True``, copy all vertex attached attributes into the new vertices.
		:returns:              A new graph with copies of the selected vertices.
		"""
		graph = Graph(self._name)
		if copyGraphDict:
			graph._dict = self._dict.copy()

		copies: dict[Vertex, Vertex] = {}
		if predicate is None:
			for vertex in self._verticesWithoutID:
				copies[vertex] = v = Vertex(None, vertex._value, graph=graph)
				if copyVertexDict:
					v._dict = vertex._dict.copy()

			for vertexID, vertex in self._verticesWithID.items():
				copies[vertex] = v = Vertex(vertexID, vertex._value, graph=graph)
				if copyVertexDict:
					v._dict = vertex._dict.copy()
		else:
			for vertex in self._verticesWithoutID:
				if predicate(vertex):
					copies[vertex] = v = Vertex(None, vertex._value, graph=graph)
					if copyVertexDict:
						v._dict = vertex._dict.copy()

			for vertexID, vertex in self._verticesWithID.items():
				if predicate(vertex):
					copies[vertex] = v = Vertex(vertexID, vertex._value, graph=graph)
					if copyVertexDict:
						v._dict = vertex._dict.copy()

		if self._entryPoints is not None:
			graph._entryPoints = {copies[vertex]: None for vertex in self._entryPoints if vertex in copies}

		if self._exitPoints is not None:
			graph._exitPoints = {copies[vertex]: None for vertex in self._exitPoints if vertex in copies}

		return graph

		# class Iterator():
		# 	visited = [False for _ in range(self.__len__())]

	# def CheckForNegativeCycles(self):
	# 	raise NotImplementedError()
	# 	# Bellman-Ford
	# 	# Floyd-Warshall
	#
	# def TravelingSalesmanProblem(self):
	# 	raise NotImplementedError()
	# 	# Held-Karp
	# 	# branch and bound
	#
	# def GetBridges(self):
	# 	raise NotImplementedError()
	#
	# def GetArticulationPoints(self):
	# 	raise NotImplementedError()
	#
	# def MinimumSpanningTree(self):
	# 	raise NotImplementedError()
	# 	# Kruskal
	# 	# Prim's algorithm
	# 	# Buruvka's algorithm

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of this graph.

		:returns: The graph's name and its vertex and edge counts.
		"""
		statistics = f", vertices: {self.VertexCount}, edges: {self.EdgeCount}"
		if self._name is None:
			return f"<graph: unnamed graph{statistics}>"
		else:
			return f"<graph: '{self._name}'{statistics}>"

	def __str__(self) -> str:
		"""
		Return a string representation of this graph.

		:returns: The graph's name, or ``"Unnamed graph"`` if it has none.
		"""
		if self._name is None:
			return "Graph: unnamed graph"
		else:
			return f"Graph: '{self._name}'"


# A class with a property named like a class - ``Graph``, ``Component`` - can't name that class in the annotation of a
# field: the class body's namespace, where annotations are evaluated, binds the name to the property.
_Graph =     Graph
_Component = Component
