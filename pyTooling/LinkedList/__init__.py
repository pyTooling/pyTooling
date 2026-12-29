# ==================================================================================================================== #
#             _____           _ _               _     _       _            _ _     _     _                             #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  | |   (_)_ __ | | _____  __| | |   (_)___| |_                           #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |   | | '_ \| |/ / _ \/ _` | |   | / __| __|                          #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| |___| | | | |   <  __/ (_| | |___| \__ \ |_                           #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_____|_|_| |_|_|\_\___|\__,_|_____|_|___/\__|                          #
# |_|    |___/                          |___/                                                                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2025-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
An object-oriented doubly linked-list data structure for Python.

.. seealso::

   :mod:`pyTooling.Tree`
      |rarr| A tree data structure.
   :mod:`pyTooling.Graph`
      |rarr| A graph data structure.
"""
from __future__            import annotations

from collections.abc       import Sized
from typing                import Generic, TypeVar, Optional as Nullable, Callable, Iterable, Generator, Any, Self

from pyTooling.Decorators  import readonly, export
from pyTooling.Exceptions  import NotInSameHierarchyError, ToolingException, InternalError as CommonInternalError
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Common      import getFullyQualifiedName
from pyTooling.DataModel   import Predicate


_NodeKey =   TypeVar("_NodeKey")
_NodeValue = TypeVar("_NodeValue")


@export
class LinkedListError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.LinkedList`."""


@export
class InternalError(LinkedListError, CommonInternalError):
	"""
	The exception is raised when the linked list's internal state became inconsistent.

	It's a :exc:`pyTooling.Exceptions.InternalError` too, so a caller catches the internal errors of all packages by one
	clause.

	The exception message states the discovered inconsistency. Please create a
	:gh:`bug report <pyTooling/pyTooling/issues>` if this exception is raised.
	"""


@export
class NotInAListError(LinkedListError):
	"""The exception is raised when a node is not assigned to any linked list."""

	_unlinkedNode: Node  #: Node that isn't part of a linked list.

	def __init__(self, message: str, /, *, unlinkedNode: Node) -> None:
		"""
		Initializes the exception with the node that isn't part of a linked list.

		:param message:      The exception's message.
		:param unlinkedNode: The node that isn't part of a linked list.
		"""
		super().__init__(message)
		self._unlinkedNode = unlinkedNode

	@readonly
	def UnlinkedNode(self) -> Node:
		"""
		Read-only property to access the node that isn't part of a linked list (:attr:`_unlinkedNode`).

		:returns: The node.
		"""
		return self._unlinkedNode


@export
class NotInSameListError(LinkedListError, NotInSameHierarchyError):
	"""The exception is raised when a node is assigned to a different linked list than expected."""


@export
class EmptyListError(LinkedListError):
	"""The exception is raised when an operation needs at least one element, but the linked list is empty."""


@export
class NodeNotFoundError(LinkedListError):
	"""The exception is raised when no node matching the search criterion was found."""


@export
class Node(Generic[_NodeKey, _NodeValue], metaclass=ExtendedType, slots=True):
	"""
	The node in an object-oriented doubly linked-list.

	It contains a reference to the doubly linked list (:attr:`_list`), the previous node (:attr:`_previous`), the next
	node (:attr:`_next`) and the data (:attr:`_value`). Optionally, a key (:attr:`_key`) can be stored for sorting
	purposes.

	The :attr:`_previous` field of the **first node** in a doubly linked list is ``None``. Similarly, the :attr:`_next`
	field of the **last node** is ``None``. ``None`` represents the end of the linked list when iterating it node-by-node.
	"""

	_linkedList:   Nullable[LinkedList[_NodeKey, _NodeValue]]  #: Reference to the doubly linked list instance.
	_previousNode: Nullable[Node[_NodeKey, _NodeValue]]        #: Reference to the previous node.
	_nextNode:     Nullable[Node[_NodeKey, _NodeValue]]        #: Reference to the next node.
	_key:          Nullable[_NodeKey]                          #: The sortable key of the node.
	_value:        _NodeValue                                  #: The value of the node.

	def __init__(
		self,
		value:        _NodeValue,
		key:          Nullable[_NodeKey] = None,
		previousNode: Nullable[Node[_NodeKey, _NodeValue]] = None,
		nextNode:     Nullable[Node[_NodeKey, _NodeValue]] = None
	) -> None:
		"""
		Initialize a linked list node.

		:param value:        Value to store in the node.
		:param key:          Optional, sortable key to store in the node.
		:param previousNode: Optional, reference to the previous node.
		:param nextNode:     Optional, reference to the next node.
		:raises TypeError:   If parameter 'previousNode' is not of type :class:`Node`.
		:raises TypeError:   If parameter 'nextNode' is not of type :class:`Node`.
		:raises ValueError:  If ``previousNode`` and ``nextNode`` belong to different linked lists. |br|
		                     A node can only be inserted between two neighbours of the same linked list.
		"""
		self._previousNode = previousNode
		self._nextNode = nextNode
		self._value = value
		self._key = key

		# Attache to previous node
		if previousNode is not None:
			if not isinstance(previousNode, Node):
				ex = TypeError("Parameter 'previous' is not of type Node.")
				ex.add_note(f"Got type '{getFullyQualifiedName(previousNode)}'.")
				raise ex

			# PreviousNode is part of a list
			if previousNode._linkedList is not None:
				self._linkedList = previousNode._linkedList
				self._linkedList._count += 1

				# Check if previous was the last node
				if previousNode._nextNode is None:
					self._nextNode = None
					self._linkedList._lastNode = self
				else:
					self._nextNode = previousNode._nextNode
					self._nextNode._previousNode = self
			else:
				self._linkedList = None

			previousNode._nextNode = self

			if nextNode is not None:
				if not isinstance(nextNode, Node):
					ex = TypeError("Parameter 'next' is not of type Node.")
					ex.add_note(f"Got type '{getFullyQualifiedName(nextNode)}'.")
					raise ex

				# 'self._linkedList' was just taken from 'previousNode', so comparing it against 'previousNode' again
				# could never differ - the two neighbours are what has to agree.
				if nextNode._linkedList is not previousNode._linkedList:
					ex = ValueError("Parameters 'previous' and 'next' belong to different linked lists.")
					ex.add_note("A node can only be inserted between two neighbours of the same linked list.")
					raise ex

				previousNode._nextNode = self
		elif nextNode is not None:
			if not isinstance(nextNode, Node):
				ex = TypeError("Parameter 'next' is not of type Node.")
				ex.add_note(f"Got type '{getFullyQualifiedName(nextNode)}'.")
				raise ex

			# NextNode is part of a list
			if nextNode._linkedList is not None:
				self._linkedList = nextNode._linkedList
				self._linkedList._count += 1

				# Check if next was the first node
				if nextNode._previousNode is None:
					self._previousNode = None
					self._linkedList._firstNode = self
				else:
					self._previousNode = nextNode._previousNode
					self._previousNode._nextNode = self
			else:
				self._linkedList = None

			nextNode._previousNode = self
		else:
			self._linkedList = None

	@readonly
	def List(self) -> Nullable[LinkedList[_NodeKey, _NodeValue]]:
		"""
		Read-only property to access the linked list, this node belongs to.

		:returns: The linked list, this node is part of, or ``None``.
		"""
		return self._linkedList

	@readonly
	def PreviousNode(self) -> Nullable[Node[_NodeKey, _NodeValue]]:
		"""
		Read-only property to access node's predecessor.

		This reference is ``None`` if the node is the first node in the doubly linked list.

		:returns: The node before the current node or ``None``.
		"""
		return self._previousNode

	@readonly
	def NextNode(self) -> Nullable[Node[_NodeKey, _NodeValue]]:
		"""
		Read-only property to access node's successor.

		This reference is ``None`` if the node is the last node in the doubly linked list.

		:returns: The node after the current node or ``None``.
		"""
		return self._nextNode

	@property
	def Key(self) -> _NodeKey:
		"""
		Property to access the node's internal key.

		The key can be a scalar or a reference to an object.

		:returns: The node's key.
		"""
		return self._key

	@Key.setter
	def Key(self, key: _NodeKey) -> None:
		self._key = key

	@property
	def Value(self) -> _NodeValue:
		"""
		Property to access the node's internal data.

		The data can be a scalar or a reference to an object.

		:returns: The node's value.
		"""
		return self._value

	@Value.setter
	def Value(self, value: _NodeValue) -> None:
		self._value = value

	def InsertNodeBefore(self, node: Node[_NodeKey, _NodeValue]) -> None:
		"""
		Insert a node before this node.

		:param node:                Node to insert.
		:raises ValueError:         If parameter 'node' is ``None``.
		:raises TypeError:          If parameter 'node' is not of type :class:`Node`.
		:raises NotInSameListError: If parameter 'node' is already part of another linked list.
		:raises NotInAListError:    If this node is not part of a linked list.
		"""
		if node is None:
			raise ValueError("Parameter 'node' is None.")

		if not isinstance(node, Node):
			ex = TypeError("Parameter 'node' is not of type Node.")
			ex.add_note(f"Got type '{getFullyQualifiedName(node)}'.")
			raise ex

		if node._linkedList is not None:
			raise NotInSameListError("Parameter 'node' belongs to another linked list.")

		if self._linkedList is None:
			raise NotInAListError("Node is not part of a linked list.", unlinkedNode=self)

		node._linkedList = self._linkedList
		node._nextNode = self
		node._previousNode = self._previousNode
		if self._previousNode is None:
			self._linkedList._firstNode = node
		else:
			self._previousNode._nextNode = node
		self._previousNode = node
		self._linkedList._count += 1

	def InsertNodeAfter(self, node: Node[_NodeKey, _NodeValue]) -> None:
		"""
		Insert a node after this node.

		:param node:                Node to insert.
		:raises ValueError:         If parameter 'node' is ``None``.
		:raises TypeError:          If parameter 'node' is not of type :class:`Node`.
		:raises NotInSameListError: If parameter 'node' is already part of another linked list.
		:raises NotInAListError:    If this node is not part of a linked list.
		"""
		if node is None:
			raise ValueError("Parameter 'node' is None.")

		if not isinstance(node, Node):
			ex = TypeError("Parameter 'node' is not of type Node.")
			ex.add_note(f"Got type '{getFullyQualifiedName(node)}'.")
			raise ex

		if node._linkedList is not None:
			raise NotInSameListError("Parameter 'node' belongs to another linked list.")

		if self._linkedList is None:
			raise NotInAListError("Node is not part of a linked list.", unlinkedNode=self)

		node._linkedList = self._linkedList
		node._previousNode = self
		node._nextNode = self._nextNode
		if self._nextNode is None:
			self._linkedList._lastNode = node
		else:
			self._nextNode._previousNode = node
		self._nextNode = node
		self._linkedList._count += 1

	# move forward
	# move backward
	# move by relative pos
	# move to position
	# move to begin
	# move to end

	# insert tuple/list/linkedlist before
	# insert tuple/list/linkedlist after

	# iterate forward for n
	# iterate backward for n

	# slice to tuple / list starting from that node

	# swap left by n
	# swap right by n

	def Remove(self) -> _NodeValue:
		"""
		Remove this node from the linked list.

		:returns: The value of the removed node.
		"""
		if self._previousNode is None:
			if self._linkedList is not None:
				self._linkedList._firstNode = self._nextNode
				self._linkedList._count -= 1

				if self._nextNode is None:
					self._linkedList._lastNode = None

				self._linkedList = None

			if self._nextNode is not None:
				self._nextNode._previousNode = None

			self._nextNode = None
		elif self._nextNode is None:
			if self._linkedList is not None:
				self._linkedList._lastNode = self._previousNode
				self._linkedList._count -= 1
				self._linkedList = None

			self._previousNode._nextNode = None
			self._previousNode = None
		else:
			self._previousNode._nextNode = self._nextNode
			self._nextNode._previousNode = self._previousNode
			self._nextNode = None
			self._previousNode = None

			if self._linkedList is not None:
				self._linkedList._count -= 1
				self._linkedList = None

		return self._value

	def IterateToFirst(self, includeSelf: bool = False) -> Generator[Node[_NodeKey, _NodeValue], None, None]:
		"""
		Return a generator iterating backward from this node to the list's first node.

		Optionally, this node can be included into the generated sequence.

		:param includeSelf: Optional, if ``True``, include this node into the sequence, otherwise start at previous node.
		:returns:           A sequence of nodes towards the list's first node.
		"""
		previousNode = self._previousNode

		if includeSelf:
			yield self

		node = previousNode
		while node is not None:
			previousNode = node._previousNode
			yield node
			node = previousNode

	def IterateToLast(self, includeSelf: bool = False) -> Generator[Node[_NodeKey, _NodeValue], None, None]:
		"""
		Return a generator iterating forward from this node to the list's last node.

		Optionally, this node can be included into the generated sequence by setting.

		:param includeSelf: Optional, if ``True``, include this node into the sequence, otherwise start at next node.
		:returns:           A sequence of nodes towards the list's last node.
		"""
		nextNode = self._nextNode

		if includeSelf:
			yield self

		node = nextNode
		while node is not None:
			nextNode = node._nextNode
			yield node
			node = nextNode

	def __repr__(self) -> str:
		"""
		Return a detailed string representation of this node.

		:returns: The node's value, prefixed by its kind.
		"""
		return f"Node: {self._value}"


@export
class LinkedList(Generic[_NodeKey, _NodeValue], metaclass=ExtendedType, slots=True):
	"""An object-oriented doubly linked-list."""

	_firstNode: Nullable[Node[_NodeKey, _NodeValue]]  #: Reference to the first node of the linked list.
	_lastNode:  Nullable[Node[_NodeKey, _NodeValue]]  #: Reference to the last node of the linked list.
	_count:     int                                   #: Number of nodes in the linked list.

	# allow iterable to initialize the list
	def __init__(self, nodes: Nullable[Iterable[Node[_NodeKey, _NodeValue]]] = None) -> None:
		"""
		Initialize an empty linked list.

		Optionally, an iterable can be given to initialize the linked list. The order is preserved.

		:param nodes:               Optional, iterable to initialize the linked list.
		:raises TypeError:          If parameter 'nodes' is not an :class:`iterable <typing.Iterable>`.
		:raises TypeError:          If parameter 'nodes' items are not of type :class:`Node`.
		:raises NotInSameListError: If parameter 'nodes' contains items which are already part of another linked list.
		"""
		if nodes is None:
			self._firstNode = None
			self._lastNode = None
			self._count = 0
		elif not isinstance(nodes, Iterable):
			ex = TypeError("Parameter 'nodes' is not an iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(nodes)}'.")
			raise ex
		else:
			if isinstance(nodes, Sized) and len(nodes) == 0:
				self._firstNode = None
				self._lastNode = None
				self._count = 0
				return

			try:
				first = next(iterator := iter(nodes))
			except StopIteration:
				self._firstNode = None
				self._lastNode = None
				self._count = 0
				return

			if not isinstance(first, Node):
				ex = TypeError("First element in parameter 'nodes' is not of type Node.")
				ex.add_note(f"Got type '{getFullyQualifiedName(first)}'.")
				raise ex
			elif first._linkedList is not None:
				raise NotInSameListError("First element in parameter 'nodes' is assigned to different list.")

			position = 1
			first._linkedList = self
			first._previousNode = None
			self._firstNode = previous = node = first

			for node in iterator:
				if not isinstance(node, Node):
					ex = TypeError(f"{position}. element in parameter 'nodes' is not of type Node.")
					ex.add_note(f"Got type '{getFullyQualifiedName(node)}'.")
					raise ex
				elif node._linkedList is not None:
					raise NotInSameListError(f"{position}. element in parameter 'nodes' is assigned to different list.")

				node._linkedList = self
				node._previousNode = previous
				previous._nextNode = node

				previous = node
				position += 1

			self._lastNode = node
			self._count = position
			node._nextNode = None

	@classmethod
	def FromValues(cls, values: Iterable[_NodeValue]) -> Self:
		"""
		Create a linked list from values: a new node for each value, in the same order.

		:param values:      Iterable of the values.
		:returns:           A new linked list.
		:raises ValueError: If parameter 'values' is None.
		:raises TypeError:  If parameter 'values' is not an :class:`iterable <typing.Iterable>`.

		.. seealso::

		   :meth:`ToList`, :meth:`ToTuple`
		      |rarr| Convert a linked list to a list or tuple of its values.
		"""
		if values is None:
			raise ValueError("Parameter 'values' is None.")
		elif not isinstance(values, Iterable):
			ex = TypeError("Parameter 'values' is not an iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(values)}'.")
			raise ex

		return cls(Node(value) for value in values)

	@readonly
	def IsEmpty(self) -> bool:
		"""
		Read-only property to return, if the linked list has no nodes (:attr:`_count`).

		:returns: ``True``, if the linked list is empty, otherwise ``False``.
		"""
		return self._count == 0

	@readonly
	def Count(self) -> int:
		"""
		Read-only property to access the number of nodes in the linked list.

		:returns: Number of nodes.
		"""
		return self._count

	@readonly
	def FirstNode(self) -> Nullable[Node[_NodeKey, _NodeValue]]:
		"""
		Read-only property to access the first node in the linked list.

		In case the list is empty, ``None`` is returned.

		:returns: First node.
		"""
		return self._firstNode

	@readonly
	def LastNode(self) -> Nullable[Node[_NodeKey, _NodeValue]]:
		"""
		Read-only property to access the last node in the linked list.

		In case the list is empty, ``None`` is returned.

		:returns: Last node.
		"""
		return self._lastNode

	def Clear(self) -> None:
		"""
		Clear the linked list.

		Every node is removed: afterwards, it belongs to no linked list and has neither a previous nor a next node, so it
		can be inserted into a linked list again.
		"""
		node = self._firstNode
		while node is not None:
			nextNode =           node._nextNode
			node._linkedList =   None
			node._previousNode = None
			node._nextNode =     None
			node =               nextNode

		self._firstNode = None
		self._lastNode =  None
		self._count =     0

	def InsertBeforeFirst(self, node: Node[_NodeKey, _NodeValue]) -> None:
		"""
		Insert a node before the first node.

		:param node:                Node to insert.
		:raises ValueError:         If parameter 'node' is ``None``.
		:raises TypeError:          If parameter 'node' is not of type :class:`Node`.
		:raises NotInSameListError: If parameter 'node' is already part of another linked list.
		"""
		if node is None:
			raise ValueError("Parameter 'node' is None.")

		if not isinstance(node, Node):
			ex = TypeError("Parameter 'node' is not of type Node.")
			ex.add_note(f"Got type '{getFullyQualifiedName(node)}'.")
			raise ex

		if node._linkedList is not None:
			raise NotInSameListError("Parameter 'node' belongs to another linked list.")

		node._linkedList = self
		node._previousNode = None
		node._nextNode = self._firstNode
		if self._firstNode is None:
			self._lastNode = node
		else:
			self._firstNode._previousNode = node
		self._firstNode = node
		self._count += 1

	def InsertAfterLast(self, node: Node[_NodeKey, _NodeValue]) -> None:
		"""
		Insert a node after the last node.

		:param node:                Node to insert.
		:raises ValueError:         If parameter 'node' is ``None``.
		:raises TypeError:          If parameter 'node' is not of type :class:`Node`.
		:raises NotInSameListError: If parameter 'node' is already part of another linked list.
		"""
		if node is None:
			raise ValueError("Parameter 'node' is None.")

		if not isinstance(node, Node):
			ex = TypeError("Parameter 'node' is not of type Node.")
			ex.add_note(f"Got type '{getFullyQualifiedName(node)}'.")
			raise ex

		if node._linkedList is not None:
			raise NotInSameListError("Parameter 'node' belongs to another linked list.")

		node._linkedList = self
		node._nextNode = None
		node._previousNode = self._lastNode
		if self._lastNode is None:
			self._firstNode = node
		else:
			self._lastNode._nextNode = node
		self._lastNode = node
		self._count += 1

	def RemoveFirst(self) -> Node[_NodeKey, _NodeValue]:
		"""
		Remove first node from linked list.

		:returns:               First node.
		:raises EmptyListError: If linked list is empty.
		"""
		if self._firstNode is None:
			raise EmptyListError("Linked list is empty.")

		node = self._firstNode
		self._firstNode = node._nextNode
		if self._firstNode is None:
			self._lastNode = None
			self._count = 0
		else:
			self._firstNode._previousNode = None
			self._count -= 1

		node._linkedList = None
		node._nextNode = None
		return node

	def RemoveLast(self) -> Node[_NodeKey, _NodeValue]:
		"""
		Remove last node from linked list.

		:returns:               Last node.
		:raises EmptyListError: If linked list is empty.
		"""
		if self._lastNode is None:
			raise EmptyListError("Linked list is empty.")

		node = self._lastNode
		self._lastNode = node._previousNode
		if self._lastNode is None:
			self._firstNode = None
			self._count = 0
		else:
			self._lastNode._nextNode = None
			self._count -= 1

		node._linkedList = None
		node._previousNode = None
		return node

	def RemoveByIndex(self, index: int) -> Node[_NodeKey, _NodeValue]:
		"""
		Remove the node at the given position from linked list.

		:param index:       Position of the node to remove. A negative position counts from the last node (``-1``).
		:returns:           Removed node.
		:raises ValueError: If parameter 'index' is None.
		:raises TypeError:  If parameter 'index' is not of type :class:`int`.
		:raises ValueError: If parameter 'index' is out of range, which includes an empty list.

		.. note::

		   The algorithm starts iterating nodes from the shorter end.
		"""
		node = self.GetNodeByIndex(index)
		node.Remove()

		return node

	def GetNodeByIndex(self, index: int) -> Node[_NodeKey, _NodeValue]:
		"""
		Access a node in the linked list by position.

		:param index:          Node position to access. A negative position counts from the last node (``-1``).
		:returns:              Node at the given position.
		:raises ValueError:    If parameter 'index' is None.
		:raises TypeError:     If parameter 'index' is not of type :class:`int`.
		:raises ValueError:    If parameter 'index' is out of range, which includes an empty list.
		:raises InternalError: If the node at that position could not be reached, so the list's internal state is
		                       inconsistent.

		.. note::

		   The algorithm starts iterating nodes from the shorter end.
		"""
		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex

		if self._firstNode is None or self._lastNode is None:
			ex = ValueError("Parameter 'index' is out of range.")
			ex.add_note("Linked list is empty.")
			raise ex

		position = index + self._count if index < 0 else index
		if position == 0:
			return self._firstNode
		elif position == self._count - 1:
			return self._lastNode
		elif position < 0 or position >= self._count:
			ex = ValueError("Parameter 'index' is out of range.")
			ex.add_note(f"Linked list has {self._count} elements. Requested index: {index}.")
			raise ex

		if position < self._count / 2:
			pos = 1
			node = self._firstNode._nextNode
			while node is not None:
				if pos == position:
					return node

				node = node._nextNode
				pos += 1
			else:  # pragma: no cover
				raise InternalError("Node position not found.")
		else:
			pos = self._count - 2
			node = self._lastNode._previousNode
			while node is not None:
				if pos == position:
					return node

				node = node._previousNode
				pos -= 1
			else:  # pragma: no cover
				raise InternalError("Node position not found.")

	def Search(self, predicate: Predicate[Node], reverse: bool = False) -> Node[_NodeKey, _NodeValue]:
		"""
		Search the list for the first node matching a predicate.

		:param predicate:          Filter function accepting a node and returning a boolean.
		:param reverse:            Optional, if ``True``, search from the last node towards the first.
		:returns:                  The first matching node.
		:raises EmptyListError:    If the list is empty.
		:raises NodeNotFoundError: If no node matches the predicate.
		"""
		if self._firstNode is None:
			raise EmptyListError("Linked list is empty.")

		if not reverse:
			node = self._firstNode
			while node is not None:
				if predicate(node):
					break

				node = node._nextNode
			else:
				raise NodeNotFoundError("Node not found.")
		else:
			node = self._lastNode
			while node is not None:
				if predicate(node):
					break

				node = node._previousNode
			else:
				raise NodeNotFoundError("Node not found.")

		return node

	def Reverse(self) -> None:
		"""
		Reverse the order of nodes in the linked list.
		"""
		if self._firstNode is None or self._firstNode is self._lastNode:
			return

		node = self._lastNode = self._firstNode

		while node is not None:
			last =               node
			node =               last._nextNode
			last._nextNode =     last._previousNode
			last._previousNode = node

		self._firstNode = last

	def Sort(self, key: Nullable[Callable[[Node[_NodeKey, _NodeValue]], Any]] = None, reverse: bool = False) -> None:
		"""
		Sort the linked list in ascending or descending order.

		The sort operation is **stable**.

		:param key:     Optional, function to access a user-defined key for sorting.
		:param reverse: Optional, if ``True``, sort in descending order, otherwise in ascending order.

		.. note::

		   The linked list is converted to an array, which is sorted by the builtin :meth:`~list.sort` (Powersort
		   algorithm). Afterward, the sorted array is used to reconstruct the linked list in requested order.
		"""
		if (self._firstNode is None) or (self._firstNode is self._lastNode):
			return

		if key is None:
			key = lambda node: node._value

		sequence = list(self.IterateFromFirst())
		sequence.sort(key=key, reverse=reverse)

		first = sequence[0]

		position = 1
		first._previousNode = None
		self._firstNode = previous = node = first

		for node in sequence[1:]:
			node._previousNode = previous
			previous._nextNode = node

			previous = node
			position += 1

		self._lastNode = node
		self._count = position
		node._nextNode = None

	def IterateFromFirst(self) -> Generator[Node[_NodeKey, _NodeValue], None, None]:
		"""
		Return a generator iterating forward from list's first node to list's last node.

		:returns: A sequence of nodes towards the list's last node.
		"""
		if self._firstNode is None:
			return

		node = self._firstNode
		while node is not None:
			nextNode = node._nextNode
			yield node
			node = nextNode

	def IterateFromLast(self) -> Generator[Node[_NodeKey, _NodeValue], None, None]:
		"""
		Return a generator iterating backward from list's last node to list's first node.

		:returns: A sequence of nodes towards the list's first node.
		"""
		if self._lastNode is None:
			return

		node = self._lastNode
		while node is not None:
			previousNode = node._previousNode
			yield node
			node = previousNode

	def ToList(self, reverse: bool = False) -> list[_NodeValue]:
		"""
		Convert the linked list to a :class:`list`.

		Optionally, the resulting list can be constructed in reverse order.

		:param reverse: Optional, if ``True``, return the values in reversed order, otherwise in normal order.
		:returns:       A list (array) of this linked list's values.
		"""
		if self._count == 0:
			return []
		elif reverse:
			return [n._value for n in self.IterateFromLast()]
		else:
			return [n._value for n in self.IterateFromFirst()]

	def ToTuple(self, reverse: bool = False) -> tuple[_NodeValue, ...]:
		"""
		Convert the linked list to a :class:`tuple`.

		Optionally, the resulting tuple can be constructed in reverse order.

		:param reverse: Optional, if ``True``, return the values in reversed order, otherwise in normal order.
		:returns:       A tuple containing the values of this linked list's nodes, from the first to the last node or in
		                reversed order.
		"""
		if self._count == 0:
			return tuple()
		elif reverse:
			return tuple(n._value for n in self.IterateFromLast())
		else:
			return tuple(n._value for n in self.IterateFromFirst())

	# Copy
	# Sort

  # merge lists
	# append / prepend lists
	# split list

	# Remove by predicate (n times)

	# Insert at position (= __setitem__)

  # insert tuple/list/linkedlist at begin
	# insert tuple/list/linkedlist at end

	# Find by position (= __getitem__)
	# Find by predicate from left (n times)
	# Find by predicate from right (n times)

	# Count by predicate

	# slice by start, length from right -> new list
	# slice by start, length from left
	# Slice by predicate

	# iterate start, length from right
	# iterate start, length from left
	# iterate by predicate

	def __len__(self) -> int:
		"""
		Returns the number of nodes in the linked list.

		:returns: Number of nodes.
		"""
		return self._count

	def __iter__(self) -> Generator[_NodeValue, None, None]:
		"""
		Iterate the values of all nodes, from the first to the last node.

		Operator ``in`` uses it to check, if a node has a value.

		:returns: A generator to iterate the values.

		.. seealso::

		   :meth:`IterateFromFirst`, :meth:`IterateFromLast`
		      |rarr| Iterate the nodes instead of their values.
		"""
		for node in self.IterateFromFirst():
			yield node._value

	def __getitem__(self, index: int) -> _NodeValue:
		"""
		Access a node's value by its index.

		:param index:       Node index to access. A negative index counts from the last node (``-1``).
		:returns:           Node's value at the given index.
		:raises ValueError: If parameter 'index' is out of range.

		.. note::

		   The algorithm starts iterating nodes from the shorter end.
		"""
		return self.GetNodeByIndex(index)._value

	def __setitem__(self, index: int, value: _NodeValue) -> None:
		"""
		Set the value of node at the given position.

		:param index:       Index of the node to modify. A negative index counts from the last node (``-1``).
		:param value:       New value for the node's value addressed by index.
		:raises ValueError: If parameter 'index' is out of range.
		"""
		self.GetNodeByIndex(index)._value = value

	def __delitem__(self, index: int) -> None:
		"""
		Remove a node at the given index.

		:param index:       Index of the node to remove. A negative index counts from the last node (``-1``).
		:raises ValueError: If parameter 'index' is out of range.
		"""
		self.GetNodeByIndex(index).Remove()
