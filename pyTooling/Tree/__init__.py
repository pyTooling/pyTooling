# ==================================================================================================================== #
#             _____           _ _             _____                                                                    #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _|_   _| __ ___  ___                                                       #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | || '__/ _ \/ _ \                                                      #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| || | |  __/  __/                                                      #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_||_|  \___|\___|                                                      #
# |_|    |___/                          |___/                                                                          #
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
A powerful tree data structure for Python.

.. seealso::

   :mod:`pyTooling.Graph`
      |rarr| A graph, of which a tree is the acyclic single-rooted case.
   :mod:`pyTooling.Graph.GraphML`
      |rarr| Writing a tree as a GraphML document.
   :mod:`pyTooling.LinkedList`
      |rarr| An object-oriented doubly linked-list data structure.
"""
from __future__            import annotations

from collections           import deque
from typing                import TypeVar, Generic, Deque, Union, Optional as Nullable, Any, Callable, Generator, \
                                  Iterable, Mapping, Hashable

from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Exceptions  import AlreadyInHierarchyError, NotInSameHierarchyError, ToolingException, \
                                  NotAChildError as CommonNotAChildError, InternalError as CommonInternalError
from pyTooling.Common      import getFullyQualifiedName
from pyTooling.DataModel   import KeyValuePairsMixin, Predicate


IDType = TypeVar("IDType", bound=Hashable)
"""A type variable for a tree's ID."""

ValueType = TypeVar("ValueType")
"""A type variable for a tree's value."""


@export
class TreeError(ToolingException):
	"""Base exception of all exceptions raised by :mod:`pyTooling.Tree`."""


@export
class InternalError(TreeError, CommonInternalError):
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
class NoSiblingsError(TreeError):
	"""
	The exception is raised when a node has no parent and thus has no siblings.

	.. hint::

	   A node with no parent is the root node of the tree.
	"""


@export
class AlreadyInTreeError(TreeError, AlreadyInHierarchyError):
	"""
	The exception is raised when the current node and the other node are already in the same tree.

	.. hint::

	   A tree a an acyclic graph without cross-edges. Thus backward edges and cross edges are permitted.
	"""

	_otherNode: Node  #: Other node, which is in the same tree already.

	def __init__(self, message: str, /, *, otherNode: Node) -> None:
		"""
		Initializes the exception with the other node, which is in the same tree already.

		:param message:   The exception's message.
		:param otherNode: The other node, which is in the same tree already.
		"""
		super().__init__(message)
		self._otherNode = otherNode

	@readonly
	def OtherNode(self) -> Node:
		"""
		Read-only property to access the other node, which is in the same tree already (:attr:`_otherNode`).

		:returns: The other node.
		"""
		return self._otherNode


@export
class NotInSameTreeError(TreeError, NotInSameHierarchyError):
	"""The exception is raised when the current node and the other node are not in the same tree."""

	_otherNode: Node  #: Other node, which is in another tree.

	def __init__(self, message: str, /, *, otherNode: Node) -> None:
		"""
		Initializes the exception with the other node, which is in another tree.

		:param message:   The exception's message.
		:param otherNode: The other node, which is in another tree.
		"""
		super().__init__(message)
		self._otherNode = otherNode

	@readonly
	def OtherNode(self) -> Node:
		"""
		Read-only property to access the other node, which is in another tree (:attr:`_otherNode`).

		:returns: The other node.
		"""
		return self._otherNode


@export
class NotAChildError(TreeError, CommonNotAChildError):
	"""
	The exception is raised when a node is not a direct child of the current node.

	.. hint::

	   A grandchild is in the same tree, but it's a child of another node.
	"""

	_child: Node  #: Node that isn't a direct child of the current node.

	def __init__(self, message: str, /, *, child: Node) -> None:
		"""
		Initializes the exception with the node that isn't a direct child of the current node.

		:param message: The exception's message.
		:param child:   The node that isn't a direct child of the current node.
		"""
		super().__init__(message)
		self._child = child

	@readonly
	def Child(self) -> Node:
		"""
		Read-only property to access the node that isn't a direct child of the current node (:attr:`_child`).

		:returns: The node.
		"""
		return self._child


@export
class Node(KeyValuePairsMixin, Generic[IDType, ValueType], metaclass=ExtendedType, slots=True):
	"""
	A **tree** data structure can be constructed of ``Node`` instances.

	Therefore, nodes can be connected to parent nodes or a parent node can add child nodes. This allows to construct a
	tree top-down or bottom-up.

	.. hint::

	   The top-down construction should be preferred, because it's slightly faster.

	Each tree uses the **root** node (a.k.a. tree-representative) to store some per-tree data structures. E.g. a list of
	all IDs in a tree. For easy and quick access to such data structures, each sibling node contains a reference to the
	root node (:attr:`_root`). In case of adding a tree to an existing tree, such data structures get merged and all added
	nodes get assigned with new root references. Use the read-only property :attr:`Root` to access the root reference.

	The reference to the parent node (:attr:`_parent`) can be access via property :attr:`Parent`. If the property's setter
	is used, a node and all its siblings are added to another tree or to a new position in the same tree.

	The references to all node's children is stored in a list (:attr:`_children`). Children, siblings, ancestors, can be
	accessed via various generators:

	* :meth:`GetAncestors` |rarr| iterate all ancestors bottom-up.
	* :meth:`GetChildren` |rarr| iterate all direct children.
	* :meth:`GetDescendants` |rarr| iterate all descendants.
	* :meth:`IterateLevelOrder` |rarr| IterateLevelOrder.
	* :meth:`IteratePreOrder` |rarr| iterate siblings in pre-order.
	* :meth:`IteratePostOrder` |rarr| iterate siblings in post-order.

	Each node can have a **unique ID** or no ID at all (``nodeID=None``). The root node is used to store all IDs in a
	dictionary (:attr:`_nodesWithID`). In case no ID is given, all such ID-less nodes are collected in a single bin and store as a
	list of nodes. An ID can be modified after the Node was created. Use the read-only property :attr:`ID` to access
	the ID.

	Each node can have a **value** (:attr:`_value`), which can be given at node creation time, or it can be assigned and/or
	modified later. Use the property :attr:`Value` to get or set the value.

	Moreover, each node can store arbitrary key-value-pairs (:class:`~pyTooling.DataModel.KeyValuePairsMixin`). Use the
	dictionary syntax to get and set key-value-pairs: ``in``, :pycode:`len(node)` and iterating a node address the
	key-value-pairs, not the children.
	"""

	_id: Nullable[IDType]                       #: Unique identifier of a node. ``None`` if not used.
	_nodesWithID: Nullable[dict[IDType, Node]]  #: Dictionary of all IDs in the tree. ``None`` if it's not the root node.
	_nodesWithoutID: Nullable[list[Node]]       #: List of all nodes without an ID in the tree. ``None`` if it's not the root node.
	_root: Nullable[Node]                       #: Reference to the root of a tree. ``self`` if it's the root node, ``None`` once deleted.
	_parent: Nullable[Node]                     #: Reference to the parent node. ``None`` if it's the root node.
	_children: list[Node]                       #: List of all children
#	_links: list['Node']

	_level: int                                 #: Level of the node (distance to the root).
	_value: Nullable[ValueType]                 #: Field to store the node's value.

	_format: Nullable[Callable[[Node], str]]    #: A node formatting function returning a one-line representation for tree-rendering.

	def __init__(
		self,
		nodeID: Nullable[IDType] = None,
		value: Nullable[ValueType] = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent: Nullable[Node] = None,
		children: Nullable[Iterable[Node]] = None,
		format: Nullable[Callable[[Node], str]] = None
	) -> None:
		"""
		.. todo:: TREE::Node::init Needs documentation.

		:param nodeID:        Optional, unique ID of a node within the whole tree data structure.
		:param value:         Optional, value of the node.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs.
		:param parent:        Optional, parent node in the tree.
		:param children:      Optional, list of child nodes.
		:param format:        Optional, node formatting function returning a one-line representation for
		                      tree-rendering.

		:raises TypeError:  If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:  If parameter parent is not an instance of Node.
		:raises ValueError: If nodeID already exists in the tree.
		:raises TypeError:  If parameter children is not iterable.
		:raises ValueError: If an element of children is not an instance of Node.
		"""
		super().__init__(keyValuePairs)

		self._id = nodeID
		self._value = value

		self._format = format

		if parent is not None and not isinstance(parent, Node):
			ex = TypeError("Parameter 'parent' is not of type 'Node'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		if parent is None:
			self._root = self
			self._parent = None
			self._level = 0

			self._nodesWithID = {}
			self._nodesWithoutID = []
			if nodeID is None:
				self._nodesWithoutID.append(self)
			else:
				self._nodesWithID[nodeID] = self
		else:
			self._root = parent._root
			self._parent = parent
			self._level = parent._level + 1
			self._nodesWithID = None
			self._nodesWithoutID = None

			if nodeID is None:
				self._root._nodesWithoutID.append(self)
			elif nodeID in self._root._nodesWithID:
				raise ValueError(f"ID '{nodeID}' already exists in this tree.")
			else:
				self._root._nodesWithID[nodeID] = self

			parent._children.append(self)

		self._children = []
		if children is not None:
			if isinstance(children, Node):
				ex = TypeError("Parameter 'children' is a single element, not an iterable of elements.")
				ex.add_note(f"Got type '{getFullyQualifiedName(children)}'.")
				raise ex
			elif not isinstance(children, Iterable):
				ex = TypeError("Parameter 'children' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(children)}'.")
				raise ex

			for child in children:
				if not isinstance(child, Node):
					ex = TypeError(f"Item '{child}' in parameter 'children' is not of type 'Node'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(child)}'.")
					raise ex

				child.Parent = self

	@readonly
	def ID(self) -> Nullable[IDType]:
		"""
		Read-only property to access the unique ID of a node (:attr:`_id`).

		If no ID was given at node construction time, ID return None.

		:returns: Unique ID of a node, if ID was given at node creation time, else None.
		"""
		return self._id

	@property
	def Value(self) -> Nullable[ValueType]:
		"""
		Property to get and set the value (:attr:`_value`) of a node.

		:returns: The value of a node.
		"""
		return self._value

	@Value.setter
	def Value(self, value: Nullable[ValueType]) -> None:
		self._value = value

	@readonly
	def Root(self) -> Node:
		"""
		Read-only property to access the tree's root node (:attr:`_root`).

		:returns: The root node (representative node) of a tree.
		"""
		return self._root

	@property
	def Parent(self) -> Nullable[Node]:
		"""
		Property to access the parent (:attr:`_parent`) of a node.

		Assigning ``None`` detaches the node from its tree, which makes it the root node of the subtree it carries.
		Assigning a node appends this node - and everything below it - to that node's tree.

		.. note::

		   As the current node might be a tree itself, appending this node to a tree can lead to a merge of trees and
		   especially to a merge of IDs. As IDs are unique, it might raise an :exc:`Exception`.

		:returns:                   The parent of a node, or ``None`` if the node is a root node.
		:raises TypeError:          If a node that is not a :class:`Node` is assigned.
		:raises AlreadyInTreeError: If the assigned parent is already a child node in this tree.
		"""
		return self._parent

	@Parent.setter
	def Parent(self, parent: Nullable[Node]) -> None:
		# TODO: is moved inside the same tree, don't move nodes in _nodesWithID and don't change _root

		if parent is None:
			self._nodesWithID = {}
			self._nodesWithoutID = []
			self._level = 0

			if self._id is None:
				self._nodesWithoutID.append(self)
				self._root._nodesWithoutID.remove(self)
			else:
				self._nodesWithID[self._id] = self
				del self._root._nodesWithID[self._id]

			for sibling in self.GetDescendants():
				sibling._root = self
				sibling._level = sibling._parent._level + 1
				if sibling._id is None:
					self._nodesWithoutID.append(sibling)
					self._root._nodesWithoutID.remove(sibling)
				else:
					self._nodesWithID[sibling._id] = sibling
					del self._root._nodesWithID[sibling._id]

			self._parent._children.remove(self)

			self._root = self
			self._parent = None
		elif not isinstance(parent, Node):
			ex = TypeError("Parameter 'parent' is not of type 'Node'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex
		else:
			if parent._root is self._root:
				raise AlreadyInTreeError(f"Parent '{parent}' is already a child node in this tree.", otherNode=parent)

			self._root = parent._root
			self._parent = parent
			self._level = parent._level + 1
			for node in self.GetDescendants():
				node._level = node._parent._level + 1
			self._SetNewRoot(self._nodesWithID, self._nodesWithoutID)
			self._nodesWithID = self._nodesWithoutID = None
			parent._children.append(self)

	@readonly
	def Siblings(self) -> tuple[Node, ...]:
		"""
		A read-only property to return a tuple of all siblings from the current node.

		If the current node is the only child, the tuple is empty.

		Siblings are child nodes of the current node's parent node, without the current node itself.

		:returns:                A tuple containing all siblings of the current node.
		:raises NoSiblingsError: If the current node has no parent node and thus no siblings.
		"""
		if self._parent is None:
			raise NoSiblingsError("Root node has no siblings.")

		return tuple([node for node in self._parent._children if node is not self])

	@readonly
	def LeftSiblings(self) -> tuple[Node, ...]:
		"""
		A read-only property to return a tuple of all siblings left from the current node.

		If the current node is the only child, the tuple is empty.

		Siblings are child nodes of the current node's parent node, without the current node itself.

		:returns:                A tuple containing all siblings left of the current node.
		:raises NoSiblingsError: If the current node has no parent node and thus no siblings.
		:raises InternalError:   If the tree's data structure is corrupted, because this node is not one of its parent's
		                         children.
		"""
		if self._parent is None:
			raise NoSiblingsError("Root node has no siblings.")

		result = []
		for node in self._parent._children:
			if node is not self:
				result.append(node)
			else:
				break
		else:
			raise InternalError("Data structure corruption: Self is not part of parent's children.")  # pragma: no cover

		return tuple(result)

	@readonly
	def RightSiblings(self) -> tuple[Node, ...]:
		"""
		A read-only property to return a tuple of all siblings right from the current node.

		If the current node is the only child, the tuple is empty.

		Siblings are child nodes of the current node's parent node, without the current node itself.

		:returns:                A tuple containing all siblings right of the current node.
		:raises NoSiblingsError: If the current node has no parent node and thus no siblings.
		:raises InternalError:   If the tree's data structure is corrupted, because this node is not one of its parent's
		                         children.
		"""
		if self._parent is None:
			raise NoSiblingsError("Root node has no siblings.")

		result = []
		iterator = iter(self._parent._children)
		for node in iterator:
			if node is self:
				break
		else:
			raise InternalError("Data structure corruption: Self is not part of parent's children.")  # pragma: no cover

		for node in iterator:
			result.append(node)

		return tuple(result)

	def _GetPathAsLinkedList(self) -> Deque[Node]:
		"""
		Compute the path from current node to root node by using a linked list (:class:`deque`).

		:meta private:
		:returns: Path from node to root node as double-ended queue (deque).
		"""
		path: Deque[Node] = deque()

		node = self
		while node is not None:
			path.appendleft(node)
			node = node._parent

		return path

	@readonly
	def Path(self) -> tuple[Node, ...]:
		"""
		Read-only property to return the path from root node to the node as a tuple of nodes.

		:returns: A tuple containing the nodes from the root node to this node.
		"""
		return tuple(self._GetPathAsLinkedList())

	@readonly
	def Level(self) -> int:
		"""
		Read-only property to access a node's level in the tree.

		The level is the distance to the root node.

		:returns: The node's level.
		"""
		return self._level

	@readonly
	def Size(self) -> int:
		"""
		Read-only property to return the size of the tree.

		:returns: Count of all nodes in the tree structure.
		"""
		return len(self._root._nodesWithID) + len(self._root._nodesWithoutID)

	@readonly
	def IsRoot(self) -> bool:
		"""
		Returns true, if the node is the root node (representative node of the tree).

		:returns: ``True``, if node is the root node.
		"""
		return self._parent is None

	@readonly
	def IsLeaf(self) -> bool:
		"""
		Returns true, if the node is a leaf node (has no children).

		:returns: ``True``, if node has no children.
		"""
		return len(self._children) == 0

	@readonly
	def Children(self) -> tuple[Node, ...]:
		"""
		Read-only property to return a tuple of all direct children (:attr:`_children`).

		:returns: A tuple containing all children, in the order they were added.
		"""
		return tuple(self._children)

	@readonly
	def ChildCount(self) -> int:
		"""
		Read-only property to return the number of direct children, but not including grand-children.

		:returns: Number of child nodes.
		"""
		return len(self._children)

	@readonly
	def HasChildren(self) -> bool:
		"""
		Returns true, if the node has child nodes.

		:returns: ``True``, if node has children.
		"""
		return len(self._children) > 0

	def _SetNewRoot(self, nodesWithIDs: dict[Node, Node], nodesWithoutIDs: list[Node]) -> None:
		"""
		Move the given nodes into this node's tree.

		:param nodesWithIDs:    Nodes with an ID, which have to stay unique within the tree.
		:param nodesWithoutIDs: Nodes without an ID.
		:raises ValueError:     If one of the IDs already exists in this tree.
		"""
		for nodeID, node in nodesWithIDs.items():
			if nodeID in self._root._nodesWithID:
				raise ValueError(f"ID '{nodeID}' already exists in this tree.")
			else:
				self._root._nodesWithID[nodeID] = node
				node._root = self._root

		for node in nodesWithoutIDs:
			self._root._nodesWithoutID.append(node)
			node._root = self._root

	def AddChild(self, child: Node) -> None:
		"""
		Add a child node to the current node of the tree.

		If ``child`` is a subtree, both trees get merged. So all nodes in ``child`` get a new :attr:`_root` assigned and
		all IDs are merged into the node's root's ID lists (:attr:`_nodesWithID`).

		:param child:               The child node to be added to the tree.
		:raises TypeError:          If parameter ``child`` is not a :class:`Node`.
		:raises AlreadyInTreeError: If parameter ``child`` is already a node in the tree.

		.. seealso::

		   :attr:`Parent`
		      |rarr| Set the parent of a node.
		   :meth:`AddChildren`
		      |rarr| Add multiple children at once.
		"""
		if not isinstance(child, Node):
			ex = TypeError("Parameter 'child' is not of type 'Node'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(child)}'.")
			raise ex

		if child._root is self._root:
			raise AlreadyInTreeError(f"Child '{child}' is already a node in this tree.", otherNode=child)

		child._root = self._root
		child._parent = self
		child._level = self._level + 1
		for node in child.GetDescendants():
			node._level = node._parent._level + 1
		self._SetNewRoot(child._nodesWithID, child._nodesWithoutID)
		child._nodesWithID = child._nodesWithoutID = None
		self._children.append(child)

	def AddChildren(self, children: Iterable[Node]) -> None:
		"""
		Add multiple children nodes to the current node of the tree.

		:param children:            The list of children nodes to be added to the tree.
		:raises ValueError:         If parameter 'children' is None.
		:raises TypeError:          If parameter 'children' is not iterable.
		:raises TypeError:          If parameter ``children`` contains an item, which is not a :class:`Node`.
		:raises AlreadyInTreeError: If parameter ``children`` contains an item, which is already a node in the tree.

		.. seealso::

		   :attr:`Parent`
		      |rarr| Set the parent of a node.
		   :meth:`AddChild`
		      |rarr| Add a child node to the tree.
		"""
		if children is None:
			raise ValueError("Parameter 'children' is None.")
		elif isinstance(children, Node):
			ex = TypeError("Parameter 'children' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(children)}'.")
			raise ex
		elif not isinstance(children, Iterable):
			ex = TypeError("Parameter 'children' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(children)}'.")
			raise ex

		for child in children:
			if not isinstance(child, Node):
				ex = TypeError(f"Item '{child}' in parameter 'children' is not of type 'Node'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(child)}'.")
				raise ex

			if child._root is self._root:
				# TODO: create a more specific exception
				raise AlreadyInTreeError(f"Child '{child}' is already a node in this tree.", otherNode=child)

			child._root = self._root
			child._parent = self
			child._level = self._level + 1
			for node in child.GetDescendants():
				node._level = node._parent._level + 1
			self._SetNewRoot(child._nodesWithID, child._nodesWithoutID)
			child._nodesWithID = child._nodesWithoutID = None
			self._children.append(child)

	def RemoveChild(self, child: Node) -> None:
		"""
		Remove a child node from the current node of the tree.

		The child is detached together with its subtree: it becomes the root node of its own tree, like assigning
		``None`` to its :attr:`Parent`. All nodes of that subtree get the child as new :attr:`_root` assigned and their
		IDs are moved from the node's root's ID lists (:attr:`_nodesWithID`) into the child's.

		:param child:           The child node to be removed from the tree.
		:raises ValueError:     If parameter 'child' is ``None``.
		:raises TypeError:      If parameter 'child' is not of type :class:`Node`.
		:raises NotAChildError: If parameter 'child' is not a direct child of the current node.

		.. seealso::

		   :attr:`Parent`
		      |rarr| Set the parent of a node.
		   :meth:`RemoveChildren`
		      |rarr| Remove multiple children at once.
		   :meth:`AddChild`
		      |rarr| Add a child node to the tree.
		"""
		if child is None:
			raise ValueError("Parameter 'child' is None.")
		elif not isinstance(child, Node):
			ex = TypeError("Parameter 'child' is not of type 'Node'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(child)}'.")
			raise ex
		elif child._parent is not self:
			raise NotAChildError(f"Node '{child}' is not a child of this node.", child=child)

		child.Parent = None

	def RemoveChildren(self, children: Iterable[Node]) -> None:
		"""
		Remove multiple children nodes from the current node of the tree.

		Each child is detached together with its subtree, like :meth:`RemoveChild` does. The children are collected
		before the first one is removed, so 'children' may iterate the current node's children, e.g.
		:meth:`GetChildren`.

		:param children:        The list of children nodes to be removed from the tree.
		:raises ValueError:     If parameter 'children' is ``None``.
		:raises TypeError:      If parameter 'children' is not iterable.
		:raises ValueError:     If parameter 'children' contains ``None``.
		:raises TypeError:      If parameter 'children' contains an item, which is not of type :class:`Node`.
		:raises NotAChildError: If parameter 'children' contains an item, which is not a direct child of the current
		                        node.

		.. seealso::

		   :attr:`Parent`
		      |rarr| Set the parent of a node.
		   :meth:`RemoveChild`
		      |rarr| Remove a child node from the tree.
		   :meth:`AddChildren`
		      |rarr| Add multiple children at once.
		"""
		if children is None:
			raise ValueError("Parameter 'children' is None.")
		elif isinstance(children, Node):
			ex = TypeError("Parameter 'children' is a single element, not an iterable of elements.")
			ex.add_note(f"Got type '{getFullyQualifiedName(children)}'.")
			raise ex
		elif not isinstance(children, Iterable):
			ex = TypeError("Parameter 'children' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(children)}'.")
			raise ex

		for child in tuple(children):
			if child is None:
				raise ValueError("Item in parameter 'children' is None.")
			elif not isinstance(child, Node):
				ex = TypeError(f"Item '{child}' in parameter 'children' is not of type 'Node'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(child)}'.")
				raise ex
			elif child._parent is not self:
				raise NotAChildError(f"Item '{child}' in parameter 'children' is not a child of this node.", child=child)

			child.Parent = None

	def Delete(self) -> None:
		"""
		Delete this node and its subtree.

		A node with a parent is removed from it first, like :meth:`RemoveChild` does. Then every node of the subtree is
		disconnected: it has no root, no parent and no children, and its key-value-pairs are removed. A deleted node
		belongs to no tree and can't be used any more. Its value is kept.

		.. seealso::

		   :ref:`Deleting a tree <STRUCT/Tree/Delete>`
		      |rarr| Reference cycles in a tree and Python's garbage collector.
		   :meth:`RemoveChild`
		      |rarr| Remove a child node, which keeps its subtree as a tree of its own.
		"""
		if self._parent is not None:
			self.Parent = None

		for node in (*self._nodesWithoutID, *self._nodesWithID.values()):
			node._root =     None
			node._parent =   None
			node._children = []
			node._dict.clear()

		self._nodesWithID =    None
		self._nodesWithoutID = None

	def GetPath(self) -> Generator[Node, None, None]:
		"""
		Compute the path from the root node to this node.

		:returns: A generator yielding the nodes from the root down to this node.
		"""
		for node in self._GetPathAsLinkedList():
			yield node

	def GetAncestors(self) -> Generator[Node, None, None]:
		"""
		Iterate the ancestors of this node.

		:returns: A generator yielding the parent, its parent, and so on up to the root node.
		"""
		node = self._parent
		while node is not None:
			yield node
			node = node._parent

	def GetCommonAncestors(self, others: Union[Node, Iterable[Node]]) -> Generator[Node, None, None]:
		"""
		Compute the common ancestors of this node and one or more other nodes.

		The nodes' paths from the root are walked in parallel and yielded as long as they are identical, so the last
		yielded node is the nearest common ancestor.

		:param others:               Another node, or an iterable of nodes, to compute the common ancestors with.
		:returns:                    A generator yielding the common ancestors, starting at the root node.
		:raises NotInSameTreeError:  If one of the given nodes is not in the same tree.
		:raises NotImplementedError: If more than one other node is given; the common ancestors of a set of nodes are
		                             not computed yet.
		"""
		if isinstance(others, Node):
			# Check for trivial case
			if others is self:
				for node in self._GetPathAsLinkedList():
					yield node
				return

			# Check if both are in the same tree.
			if self._root is not others._root:
				raise NotInSameTreeError("Node 'others' is not in the same tree.", otherNode=others)

			# Compute paths top-down and walk both paths until they deviate
			for left, right in zip(self.Path, others.Path):
				if left is right:
					yield left
				else:
					return
		elif isinstance(others, Iterable):
			raise NotImplementedError("Generator 'GetCommonAncestors' does not yet support an iterable of siblings to compute the common ancestors.")

	def GetChildren(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all direct children of the current node.

		:returns: A generator to iterate all children.

		.. seealso::

		   :meth:`GetDescendants`
		      |rarr| Iterate all descendants.
		   :meth:`IterateLevelOrder`
		      |rarr| Iterate items level-by-level, which includes the node itself as a first returned node.
		   :meth:`IteratePreOrder`
		      |rarr| Iterate items in pre-order, which includes the node itself as a first returned node.
		   :meth:`IteratePostOrder`
		      |rarr| Iterate items in post-order, which includes the node itself as a last returned node.
		"""
		for child in self._children:
			yield child

	def GetSiblings(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all siblings.

		Siblings are child nodes of the current node's parent node, without the current node itself.

		:returns:                A generator to iterate all siblings of the current node.
		:raises NoSiblingsError: If the current node has no parent node and thus no siblings.
		"""
		if self._parent is None:
			raise NoSiblingsError("Root node has no siblings.")

		for node in self._parent._children:
			if node is self:
				continue

			yield node

	def GetLeftSiblings(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all siblings left from the current node.

		Siblings are child nodes of the current node's parent node, without the current node itself.

		:returns:                A generator to iterate all siblings left of the current node.
		:raises NoSiblingsError: If the current node has no parent node and thus no siblings.
		:raises InternalError:   If the tree's data structure is corrupted, because this node is not one of its
		                         parent's children.
		"""
		if self._parent is None:
			raise NoSiblingsError("Root node has no siblings.")

		for node in self._parent._children:
			if node is self:
				break

			yield node
		else:
			raise InternalError("Data structure corruption: Self is not part of parent's children.")  # pragma: no cover

	def GetRightSiblings(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all siblings right from the current node.

		Siblings are child nodes of the current node's parent node, without the current node itself.

		:returns:                A generator to iterate all siblings right of the current node.
		:raises NoSiblingsError: If the current node has no parent node and thus no siblings.
		:raises InternalError:   If the tree's data structure is corrupted, because this node is not one of its
		                         parent's children.
		"""
		if self._parent is None:
			raise NoSiblingsError("Root node has no siblings.")

		iterator = iter(self._parent._children)
		for node in iterator:
			if node is self:
				break
		else:
			raise InternalError("Data structure corruption: Self is not part of parent's children.")  # pragma: no cover

		for node in iterator:
			yield node

	def GetDescendants(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all descendants of the current node. In contrast to `IteratePreOrder` and `IteratePostOrder`
		it doesn't include the node itself.

		:returns: A generator to iterate all descendants.

		.. seealso::

		   :meth:`GetChildren`
		      |rarr| Iterate all children, but no grand-children.
		   :meth:`IterateLevelOrder`
		      |rarr| Iterate items level-by-level, which includes the node itself as a first returned node.
		   :meth:`IteratePreOrder`
		      |rarr| Iterate items in pre-order, which includes the node itself as a first returned node.
		   :meth:`IteratePostOrder`
		      |rarr| Iterate items in post-order, which includes the node itself as a last returned node.
		"""
		for child in self._children:
			yield child
			yield from child.GetDescendants()

	def GetRelatives(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all relatives (all siblings and all their descendants) of the current node.

		:returns: A generator to iterate all relatives.
		"""
		for node in self.GetSiblings():
			yield node
			yield from node.GetDescendants()

	def GetLeftRelatives(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all left relatives (left siblings and all their descendants) of the current node.

		:returns: A generator to iterate all left relatives.
		"""
		for node in self.GetLeftSiblings():
			yield node
			yield from node.GetDescendants()

	def GetRightRelatives(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all right relatives (right siblings and all their descendants) of the current node.

		:returns: A generator to iterate all right relatives.
		"""
		for node in self.GetRightSiblings():
			yield node
			yield from node.GetDescendants()

	def IterateLeafs(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all leaf-nodes in a subtree, which subtree root is the current node.

		:returns: A generator to iterate leaf-nodes reachable from current node.
		"""
		for child in self._children:
			if child.IsLeaf:
				yield child
			else:
				yield from child.IterateLeafs()

	def IterateLevelOrder(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all siblings of the current node level-by-level top-down. In contrast to `GetDescendants`,
		this includes also the node itself as the first returned node.

		:returns: A generator to iterate all siblings level-by-level.

		.. seealso::

		   :meth:`GetChildren`
		      |rarr| Iterate all children, but no grand-children.
		   :meth:`GetDescendants`
		      |rarr| Iterate all descendants.
		   :meth:`IteratePreOrder`
		      |rarr| Iterate items in pre-order, which includes the node itself as a first returned node.
		   :meth:`IteratePostOrder`
		      |rarr| Iterate items in post-order, which includes the node itself as a last returned node.
		"""
		queue = deque([self])
		while queue:
			currentNode = queue.pop()
			yield currentNode
			for node in currentNode._children:
				queue.appendleft(node)

	def IteratePreOrder(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all siblings of the current node in pre-order. In contrast to `GetDescendants`, this includes
		also the node itself as the first returned node.

		:returns: A generator to iterate all siblings in pre-order.

		.. seealso::

		   :meth:`GetChildren`
		      |rarr| Iterate all children, but no grand-children.
		   :meth:`GetDescendants`
		      |rarr| Iterate all descendants.
		   :meth:`IterateLevelOrder`
		      |rarr| Iterate items level-by-level, which includes the node itself as a first returned node.
		   :meth:`IteratePostOrder`
		      |rarr| Iterate items in post-order, which includes the node itself as a last returned node.
		"""
		yield self
		for child in self._children:
			yield from child.IteratePreOrder()

	def IteratePostOrder(self) -> Generator[Node, None, None]:
		"""
		A generator to iterate all siblings of the current node in post-order. In contrast to `GetDescendants`, this
		includes also the node itself as the last returned node.

		:returns: A generator to iterate all siblings in post-order.

		.. seealso::

		   :meth:`GetChildren`
		      |rarr| Iterate all children, but no grand-children.
		   :meth:`GetDescendants`
		      |rarr| Iterate all descendants.
		   :meth:`IterateLevelOrder`
		      |rarr| Iterate items level-by-level, which includes the node itself as a first returned node.
		   :meth:`IteratePreOrder`
		      |rarr| Iterate items in pre-order, which includes the node itself as a first returned node.
		"""
		for child in self._children:
			yield from child.IteratePostOrder()
		yield self

	def WalkTo(self, other: Node) -> Generator[Node, None, None]:
		"""
		Returns a generator to iterate the path from node to another node.

		:param other:               Node to walk to.
		:returns:                   Generator to iterate the path from node to other node.
		:raises NotInSameTreeError: If parameter ``other`` is not part of the same tree.
		"""
		# Check for trivial case
		if other is self:
			yield from ()

		# Check if both are in the same tree.
		if self._root is not other._root:
			raise NotInSameTreeError("Node 'other' is not in the same tree.", otherNode=other)

		# Compute both paths to the root.
		# 1. Walk from self to root, until a first common ancestor is found.
		# 2. Walk from there to other (reverse paths)
		otherPath = other.Path		# TODO: Path generates a list and a tuple. Provide a generator for such a walk.
		index = len(otherPath)
		for node in self.GetAncestors():
			try:
				index = otherPath.index(node)
				break
			except ValueError:
				yield node

		for i in range(index, len(otherPath)):
			yield otherPath[i]

	def GetNodeByID(self, nodeID: IDType) -> Node:
		"""
		Lookup a node by its unique ID.

		:param nodeID:      ID of a node to lookup in the tree.
		:returns:           Node for the given ID.
		:raises ValueError: If parameter ``nodeID`` is None.
		:raises KeyError:   If parameter ``nodeID`` is not found in the tree.
		"""
		if nodeID is None:
			raise ValueError("'None' is not supported as an ID value.")

		return self._root._nodesWithID[nodeID]

	def Find(self, predicate: Predicate[Node]) -> Generator[Node, None, None]:
		"""
		Search the tree for nodes matching a predicate.

		:param predicate:            Filter function accepting a node and returning a boolean.
		:returns:                    A generator yielding the matching nodes.
		:raises NotImplementedError: Searching a tree is not implemented yet.
		"""
		raise NotImplementedError("Method 'Find' is not yet implemented.")

	def __repr__(self) -> str:
		"""
		Returns a detailed string representation of the node.

		:returns: The detailed string representation of the node.
		"""
		nodeID = parent = value = ""
		if self._id is not None:
			nodeID = f"; nodeID='{self._id}'"

		if (self._parent is not None) and (self._parent._id is not None):
			parent = f"; parent='{self._parent._id}'"

		if self._value is not None:
			value = f"; value='{self._value}'"

		return f"<node{nodeID}{parent}{value}>"

	def __str__(self) -> str:
		"""
		Return a string representation of the node.

		Order of resolution:

		1. If :attr:`_value` is not None, return the string representation of :attr:`_value`.
		2. If :attr:`_id` is not None, return the string representation of :attr:`_id`.
		3. Else, return :meth:`__repr__`.

		:returns: The resolved string representation of the node.
		"""
		if self._value is not None:
			return str(self._value)
		elif self._id is not None:
			return str(self._id)
		else:
			return self.__repr__()

	def Render(
		self,
		prefix: str = "",
		lineend: str = "\n",
		nodeMarker: str = "├─",
		lastNodeMarker: str = "└─",
		bypassMarker: str = "│ "
	) -> str:
		"""
		Render the tree as ASCII art.

		:param prefix:         Optional, a string printed in front of every line, e.g. for indentation. Default: ``""``.
		:param lineend:        Optional, a string printed at the end of every line. Default: ``"\\n"``.
		:param nodeMarker:     Optional, a string printed before every non-last tree node. Default: ``"├─"``.
		:param lastNodeMarker: Optional, a string printed before every last tree node. Default: ``"└─"``.
		:param bypassMarker:   Optional, a string printed when there are further nodes in the parent level.
		                       Default: ``"│ "``.
		:returns:              A rendered tree as multiline string.
		"""
		emptyMarker = " " * len(bypassMarker)

		def _render(node: Node, markers: str):
			"""
			Nested function for recursion.

			:param node:    The node whose children are rendered.
			:param markers: The prefix of the current level, assembled from the join and bypass markers.
			:returns:       The rendered lines of that subtree.
			"""
			result = []

			if node.HasChildren:
				for child in node._children[:-1]:
					nodeRepresentation = child._format(child) if child._format else str(child)
					result.append(f"{prefix}{markers}{nodeMarker}{nodeRepresentation}{lineend}")
					result.extend(_render(child, markers + bypassMarker))

				# last child node
				child = node._children[-1]
				nodeRepresentation = child._format(child) if child._format else str(child)
				result.append(f"{prefix}{markers}{lastNodeMarker}{nodeRepresentation}{lineend}")
				result.extend(_render(child, markers + emptyMarker))

			return result

		# Root element
		nodeRepresentation = self._format(self) if self._format else str(self)
		result = [f"{prefix}{nodeRepresentation}{lineend}"]
		result.extend(_render(self, ""))

		return "".join(result)
