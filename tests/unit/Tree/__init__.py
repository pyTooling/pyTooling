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
Unit tests for :mod:`pyTooling.Tree`: construction, merging and splitting of trees, the loop detection, the
iteration methods, and the rendering of a tree.
"""
from gc                 import disable as gc_disable, enable as gc_enable, isenabled as gc_isenabled
from typing             import Any, Optional as Nullable, List, Tuple, Dict
from weakref            import ref

from pytest             import mark

from pyTooling.Platform import CurrentPlatform
from pyTooling.Tree     import Node, AlreadyInTreeError, NoSiblingsError, NotAChildError, NotInSameTreeError
from pyTooling.Testing  import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Construction(Testcase):
	def test_SingleNode(self) -> None:
		root: Node[Nullable[Any], int] = Node()

		self.assertIs(root, root.Root)
		self.assertIsNone(root.Parent)
		self.assertIsNone(root.ID)
		self.assertEqual(0, root.Level)
		self.assertEqual(0, root.ChildCount)
		self.assertTrue(root.IsRoot)
		self.assertTrue(root.IsLeaf)

	def test_NewNodeWithParent(self) -> None:
		root = Node()
		children = [Node(parent=root), Node(parent=root)]

		self.assertIs(root, root.Root)
		self.assertIsNone(root.ID)
		self.assertIsNone(root.Parent)
		self.assertEqual(0, root.Level)
		self.assertTrue(root.IsRoot)
		self.assertFalse(root.IsLeaf)
		self.assertTrue(root.HasChildren)

		for child in children:
			self.assertIs(root, child.Root)
			self.assertIsNone(child.ID)
			self.assertEqual(1, child.Level)
			self.assertFalse(child.IsRoot)
			self.assertTrue(child.IsLeaf)
			self.assertFalse(child.HasChildren)
			self.assertListEqual([root, child], list(child.Path))
			self.assertListEqual([root, child], list(child.GetPath()))
			self.assertListEqual([root], list(child.GetAncestors()))

		self.assertListEqual(children, list(root.GetChildren()))
#		self.assertListEqual(children, [child for child in root.GetSiblings()])

	def test_NewNodeWithChildren(self) -> None:
		children = [Node(), Node()]
		root = Node(children=children)

		self.assertIs(root, root.Root)
		self.assertIsNone(root.ID)
		self.assertIsNone(root.Parent)
		self.assertEqual(0, root.Level)
		self.assertTrue(root.IsRoot)
		self.assertFalse(root.IsLeaf)
		self.assertTrue(root.HasChildren)

		for child in children:
			self.assertIs(root, child.Root)
			self.assertIsNone(child.ID)
			self.assertEqual(1, child.Level)
			self.assertFalse(child.IsRoot)
			self.assertTrue(child.IsLeaf)
			self.assertFalse(child.HasChildren)
			self.assertListEqual([root, child], list(child.Path))
			self.assertListEqual([root, child], list(child.GetPath()))
			self.assertListEqual([root], list(child.GetAncestors()))

		self.assertListEqual(children, list(root.GetChildren()))
		self.assertListEqual(children, list(root.GetDescendants()))

	def test_GrandChildren(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root)]
		grandChildren = [Node(4, parent=children[0]), Node(5, parent=children[0]), Node(6, parent=children[1]), Node(7, parent=children[1])]

		self.assertIs(root, root.Root)
		self.assertIsNone(root.Parent)
		self.assertEqual(0, root.Level)
		self.assertTrue(root.IsRoot)
		self.assertFalse(root.IsLeaf)
		self.assertTrue(root.HasChildren)

		for child in children:
			self.assertIs(root, child.Root)
			self.assertEqual(1, child.Level)
			self.assertFalse(child.IsRoot)
			self.assertFalse(child.IsLeaf)
			self.assertTrue(child.HasChildren)
			self.assertListEqual([root, child], list(child.Path))
			self.assertListEqual([root, child], list(child.GetPath()))
			self.assertListEqual([root], list(child.GetAncestors()))

		self.assertListEqual(children, list(root.GetChildren()))

		for grandChild in grandChildren:
			self.assertIs(root, grandChild.Root)
			self.assertEqual(2, grandChild.Level)
			self.assertFalse(grandChild.IsRoot)
			self.assertTrue(grandChild.IsLeaf)
			self.assertFalse(grandChild.HasChildren)
			self.assertListEqual([root, grandChild.Parent, grandChild], list(grandChild.Path))
			self.assertListEqual([root, grandChild.Parent, grandChild], list(grandChild.GetPath()))
			self.assertListEqual([grandChild.Parent, root], list(grandChild.GetAncestors()))

		self.assertListEqual(
			[children[0], grandChildren[0], grandChildren[1], children[1], grandChildren[2], grandChildren[3]],
			list(root.GetDescendants())
		)

	def test_AddChild(self) -> None:
		root = Node(1)
		child = Node(2)

		root.AddChild(child)

		self.assertIs(root, root.Root)
		self.assertEqual(0, root.Level)
		self.assertTrue(root.IsRoot)
		self.assertTrue(root.HasChildren)
		self.assertFalse(root.IsLeaf)
		self.assertListEqual([child], list(root.GetChildren()))

		self.assertIs(root, child.Root)
		self.assertEqual(1, child.Level)
		self.assertFalse(child.IsRoot)
		self.assertTrue(child.IsLeaf)
		self.assertFalse(child.HasChildren)
		self.assertIs(root, child.Parent)

	def test_AddChildTree(self) -> None:
		root = Node(1)
		child = Node(2)
		grandChild = Node(3, parent=child)

		root.AddChild(child)

		self.assertIs(root, root.Root)
		self.assertEqual(0, root.Level)
		self.assertTrue(root.IsRoot)
		self.assertTrue(root.HasChildren)
		self.assertFalse(root.IsLeaf)
		self.assertListEqual([child], list(root.GetChildren()))

		self.assertIs(root, child.Root)
		self.assertEqual(1, child.Level)
		self.assertFalse(child.IsRoot)
		self.assertFalse(child.IsLeaf)
		self.assertTrue(child.HasChildren)
		self.assertIs(root, child.Parent)

		self.assertIs(root, grandChild.Root)
		self.assertEqual(2, grandChild.Level)
		self.assertFalse(grandChild.IsRoot)
		self.assertTrue(grandChild.IsLeaf)
		self.assertFalse(grandChild.HasChildren)
		self.assertIs(child, grandChild.Parent)

	def test_AddChildren(self) -> None:
		root = Node(1)
		children = [Node(11), Node(12)]
		grandChildren = [
			Node(111, parent=children[0]), Node(112, parent=children[0]),
			Node(121, parent=children[1]), Node(122, parent=children[1])
		]

		root.AddChildren(children)

		self.assertIs(root, root.Root)
		self.assertEqual(0, root.Level)
		self.assertTrue(root.IsRoot)
		self.assertTrue(root.HasChildren)
		self.assertFalse(root.IsLeaf)
		self.assertListEqual(children, list(root.GetChildren()))

		for child in children:
			self.assertIs(root, child.Root)
			self.assertEqual(1, child.Level)
			self.assertFalse(child.IsRoot)
			self.assertFalse(child.IsLeaf)
			self.assertTrue(child.HasChildren)
			self.assertIs(root, child.Parent)

		for grandChild in grandChildren:
			self.assertIs(root, grandChild.Root)
			self.assertEqual(2, grandChild.Level)
			self.assertFalse(grandChild.IsRoot)
			self.assertTrue(grandChild.IsLeaf)
			self.assertFalse(grandChild.HasChildren)

	def test_SetParent(self) -> None:
		root = Node(1)
		child = Node(2)

		child.Parent = root

		self.assertIs(root, root.Root)
		self.assertEqual(0, root.Level)
		self.assertTrue(root.IsRoot)
		self.assertTrue(root.HasChildren)
		self.assertFalse(root.IsLeaf)
		self.assertListEqual([child], list(root.GetChildren()))

		self.assertIs(root, child.Root)
		self.assertEqual(1, child.Level)
		self.assertFalse(child.IsRoot)
		self.assertTrue(child.IsLeaf)
		self.assertFalse(child.HasChildren)
		self.assertIs(root, child.Parent)


class MergeTree(Testcase):
	def test_SetParent(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root)]

		root1 = Node(11)
		children1 = [Node(12, parent=root1), Node(13, parent=root1)]

		root2 = Node(21)
		children2 = [Node(22, parent=root2), Node(23, parent=root2)]

		root1.Parent = children[0]
		root2.Parent = children[1]

		nodes = [root1, root2] + children1 + children2
		for child in children:
			self.assertFalse(child.IsLeaf)

		for node in nodes:
			self.assertFalse(node.IsRoot)
			self.assertIs(root, node.Root)

		# check if sub trees IDs are now in main tree

	def test_AddChild(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root)]

		root1 = Node(11)
		children1 = [Node(12, parent=root1), Node(13, parent=root1)]

		root2 = Node(21)
		children2 = [Node(22, parent=root2), Node(23, parent=root2)]

		children[0].AddChild(root1)
		children[1].AddChild(root2)

		nodes = [root1, root2] + children1 + children2
		for child in children:
			self.assertFalse(child.IsLeaf)

		for node in nodes:
			self.assertFalse(node.IsRoot)
			self.assertIs(root, node.Root)

	def test_AddChildren(self) -> None:
		root1 = Node(1)
		children1 = [Node(11, parent=root1), Node(12, parent=root1)]
		root2 = Node(2)
		children2 = [Node(21, parent=root2), Node(22, parent=root2)]
		root3 = Node(3)

		root1.AddChildren((root2, root3))

		self.assertEqual(2 + len(children1), len(tuple(root1.GetDescendants())) - len(children2))
		for node in (root2, root3):
			self.assertIs(root1, node.Parent)
			self.assertIs(root1, node.Root)
			self.assertEqual(1, node.Level)

		# the merged tree carries the grandchildren with it
		for node in children2:
			self.assertIs(root1, node.Root)
			self.assertEqual(2, node.Level)

	def test_AddChildren_AlreadyInTree(self) -> None:
		root = Node(1)
		child = Node(11, parent=root)

		with self.assertRaises(AlreadyInTreeError) as context:
			root.AddChildren((Node(2), child))

		self.assertIs(child, context.exception.OtherNode)

	def test_Parent_AlreadyInTree(self) -> None:
		root = Node(1)
		child = Node(11, parent=root)

		with self.assertRaises(AlreadyInTreeError) as context:
			root.Parent = child

		self.assertIs(child, context.exception.OtherNode)

	def test_NotInSameTree(self) -> None:
		root = Node(1)
		other = Node(2)

		with self.assertRaises(NotInSameTreeError) as context:
			list(root.WalkTo(other))

		self.assertIs(other, context.exception.OtherNode)

		with self.assertRaises(NotInSameTreeError) as context:
			list(root.GetCommonAncestors(other))

		self.assertIs(other, context.exception.OtherNode)

	def test_TreeErrors_MessageOnly(self) -> None:
		"""The other node is required: raising an exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as alreadyCapture:
			raise AlreadyInTreeError("Already in tree.")

		self.assertIn("'otherNode'", str(alreadyCapture.exception))

		with self.assertRaises(TypeError) as notInSameCapture:
			raise NotInSameTreeError("Not in the same tree.")

		self.assertIn("'otherNode'", str(notInSameCapture.exception))

	def test_AddChildren_TypeError(self) -> None:
		root = Node(1)

		with self.assertRaises(TypeError):
			root.AddChildren((Node(2), "not a node"))


class SplitTree(Testcase):
	def test_SplitTreeWithoutIDs(self) -> None:
		root = Node()
		children = [Node(parent=root), Node(parent=root)]

		root1 = Node(parent=children[0])
		children1 = [Node(parent=root1), Node(parent=root1)]

		oldSize = root.Size

		root1.Parent = None

		self.assertTrue(children[0].IsLeaf)
		self.assertEqual(0, children[0].ChildCount)

		self.assertEqual(oldSize, root.Size + root1.Size)
		self.assertEqual(len(children), root.ChildCount)
		self.assertEqual(len(children1), root1.ChildCount)

		self.assertIsNone(root1.Parent)
		self.assertTrue(root1.IsRoot)
		self.assertIs(root1, root1.Root)
		self.assertEqual(0, root1.Level)
		for node in children1:
			self.assertIs(root1, node.Root)
			self.assertEqual(1, node.Level)

	def test_SplitTreeWithIDs(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root)]

		root1 = Node(11, parent=children[0])
		children1 = [Node(12, parent=root1), Node(13, parent=root1)]

		oldSize = root.Size

		root1.Parent = None

		self.assertTrue(children[0].IsLeaf)
		self.assertEqual(0, children[0].ChildCount)

		self.assertEqual(oldSize, root.Size + root1.Size)
		self.assertEqual(len(children), root.ChildCount)
		self.assertEqual(len(children1), root1.ChildCount)

		self.assertIsNone(root1.Parent)
		self.assertTrue(root1.IsRoot)
		self.assertIs(root1, root1.Root)
		self.assertEqual(0, root1.Level)
		for node in children1:
			self.assertIs(root1, node.Root)
			self.assertEqual(1, node.Level)

		for node in [root1] + children1:
			self.assertIs(node, root1.GetNodeByID(node.ID))
			with self.assertRaises(KeyError):
				_ = root.GetNodeByID(node.ID)

	def test_RemoveChild(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root)]

		root1 = Node(11, parent=children[0])
		children1 = [Node(12, parent=root1), Node(13, parent=root1)]

		oldSize = root.Size

		children[0].RemoveChild(root1)

		self.assertTrue(children[0].IsLeaf)
		self.assertEqual(0, children[0].ChildCount)

		self.assertEqual(oldSize - 3, root.Size)
		self.assertEqual(3, root1.Size)
		self.assertEqual(len(children), root.ChildCount)
		self.assertEqual(len(children1), root1.ChildCount)

		self.assertIsNone(root1.Parent)
		self.assertTrue(root1.IsRoot)
		self.assertIs(root1, root1.Root)
		self.assertEqual(0, root1.Level)
		for node in children1:
			self.assertIs(root1, node.Root)
			self.assertEqual(1, node.Level)

		for node in [root1] + children1:
			self.assertIs(node, root1.GetNodeByID(node.ID))
			with self.assertRaises(KeyError):
				_ = root.GetNodeByID(node.ID)

	def test_RemoveChild_WithoutIDs(self) -> None:
		root = Node()
		child = Node(parent=root)
		grandChild = Node(parent=child)

		root.RemoveChild(child)

		self.assertEqual(1, root.Size)
		self.assertEqual(2, child.Size)
		self.assertIs(child, child.Root)
		self.assertIs(child, grandChild.Root)
		self.assertEqual(1, grandChild.Level)

	def test_RemoveChild_None(self) -> None:
		root = Node()

		with self.assertRaises(ValueError) as context:
			root.RemoveChild(None)

		self.assertEqual("Parameter 'child' is None.", str(context.exception))

	def test_RemoveChild_TypeError(self) -> None:
		root = Node()

		with self.assertRaises(TypeError) as context:
			root.RemoveChild(2)

		self.assertEqual("Parameter 'child' is not of type 'Node'.", str(context.exception))

	def test_RemoveChild_NotAChild(self) -> None:
		root = Node(1)
		child = Node(2, parent=root)
		grandChild = Node(3, parent=child)

		with self.assertRaises(NotAChildError) as context:
			root.RemoveChild(grandChild)

		self.assertEqual("Node '3' is not a child of this node.", str(context.exception))
		self.assertIs(grandChild, context.exception.Child)
		self.assertIs(child, grandChild.Parent)
		self.assertEqual(3, root.Size)

	def test_RemoveChildren(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root), Node(4, parent=root)]
		grandChild = Node(21, parent=children[0])

		root.RemoveChildren((children[0], children[2]))

		self.assertEqual(2, root.Size)
		self.assertEqual(1, root.ChildCount)
		self.assertIs(children[1], root.Children[0])
		for child in (children[0], children[2]):
			self.assertIsNone(child.Parent)
			self.assertIs(child, child.Root)
			self.assertEqual(0, child.Level)

		self.assertIs(children[0], grandChild.Root)
		self.assertEqual(1, grandChild.Level)

	def test_RemoveChildren_GetChildren(self) -> None:
		root = Node()
		children = [Node(parent=root), Node(parent=root), Node(parent=root)]

		root.RemoveChildren(root.GetChildren())

		self.assertTrue(root.IsLeaf)
		self.assertEqual(1, root.Size)
		for child in children:
			self.assertTrue(child.IsRoot)

	def test_RemoveChildren_None(self) -> None:
		root = Node()

		with self.assertRaises(ValueError) as context:
			root.RemoveChildren(None)

		self.assertEqual("Parameter 'children' is None.", str(context.exception))

	def test_Children_Node(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		with self.assertRaises(TypeError) as context:
			_ = Node(children=Node())

		self.assertEqual("Parameter 'children' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Tree.Node'."], context.exception.__notes__)

	def test_AddChildren_Node(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		root = Node()

		with self.assertRaises(TypeError) as context:
			root.AddChildren(Node())

		self.assertEqual("Parameter 'children' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Tree.Node'."], context.exception.__notes__)

	def test_AddChildren_None(self) -> None:
		root = Node()

		with self.assertRaises(ValueError) as context:
			root.AddChildren(None)

		self.assertEqual("Parameter 'children' is None.", str(context.exception))

	def test_AddChildren_NotIterable(self) -> None:
		root = Node()

		with self.assertRaises(TypeError) as context:
			root.AddChildren(2)

		self.assertEqual("Parameter 'children' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_RemoveChildren_Node(self) -> None:
		"""An element iterates its key-value-pairs, so it isn't an iterable of elements."""
		root =  Node()
		child = Node(parent=root)

		with self.assertRaises(TypeError) as context:
			root.RemoveChildren(child)

		self.assertEqual("Parameter 'children' is a single element, not an iterable of elements.", str(context.exception))
		self.assertListEqual(["Got type 'pyTooling.Tree.Node'."], context.exception.__notes__)

	def test_RemoveChildren_NotIterable(self) -> None:
		root = Node()

		with self.assertRaises(TypeError) as context:
			root.RemoveChildren(2)

		self.assertEqual("Parameter 'children' is not iterable.", str(context.exception))

	def test_RemoveChildren_ItemNone(self) -> None:
		root = Node()
		child = Node(parent=root)

		with self.assertRaises(ValueError) as context:
			root.RemoveChildren((child, None))

		self.assertEqual("Item in parameter 'children' is None.", str(context.exception))

	def test_RemoveChildren_ItemTypeError(self) -> None:
		root = Node()
		child = Node(parent=root)

		with self.assertRaises(TypeError) as context:
			root.RemoveChildren((child, 2))

		self.assertEqual("Item '2' in parameter 'children' is not of type 'Node'.", str(context.exception))

	def test_RemoveChildren_NotAChild(self) -> None:
		root = Node(1)
		child = Node(2, parent=root)

		other = Node(3)

		with self.assertRaises(NotAChildError) as context:
			root.RemoveChildren((child, other))

		self.assertEqual("Item '3' in parameter 'children' is not a child of this node.", str(context.exception))
		self.assertIs(other, context.exception.Child)

	def test_NotAChildError_MessageOnly(self) -> None:
		"""The node is required: raising the exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as context:
			raise NotAChildError("Not a child.")

		self.assertIn("'child'", str(context.exception))


class Value:
	"""A weak-referenceable node value: a weak reference to it tells if the node holding it was freed."""


def _treeHoldingValue(delete: bool) -> ref:
	"""
	Build a tree of nodes with and without ID and with key-value-pairs, and drop every reference to it.

	:param delete: If ``True``, the tree is deleted before the last reference is dropped.
	:returns:      A weak reference to the value of a leaf node.
	"""
	value = Value()
	root = Node(nodeID=0, keyValuePairs={"key": "value"})
	node = Node(parent=root)
	Node(nodeID=1, value=value, parent=node)
	Node(parent=root)

	if delete:
		root.Delete()

	return ref(value)


class DeleteTree(Testcase):
	"""Deleting a node deletes its subtree and disconnects its nodes from each other."""

	def test_Root(self) -> None:
		root = Node(nodeID=0, keyValuePairs={"key": "value"})
		node1 = Node(nodeID=1, parent=root)
		node2 = Node(parent=node1)

		root.Delete()

		for node in (root, node1, node2):
			self.assertIsNone(node.Root)
			self.assertIsNone(node.Parent)
			self.assertEqual(0, node.ChildCount)
			self.assertEqual(0, len(node))

	def test_Subtree(self) -> None:
		"""A deleted subtree leaves its tree; the other nodes stay as they were."""
		root = Node(nodeID=0)
		node1 = Node(nodeID=1, parent=root)
		node2 = Node(nodeID=2, parent=root)
		node3 = Node(nodeID=3, parent=node1)
		node4 = Node(parent=node1)

		node1.Delete()

		self.assertEqual(1, root.ChildCount)
		self.assertIs(node2, root.Children[0])
		self.assertEqual(2, root.Size)
		self.assertIs(node2, root.GetNodeByID(2))
		with self.assertRaises(KeyError):
			root.GetNodeByID(3)

		for node in (node1, node3, node4):
			self.assertIsNone(node.Root)
			self.assertIsNone(node.Parent)
			self.assertEqual(0, node.ChildCount)

	def test_ValueIsKept(self) -> None:
		root = Node(value=42)

		root.Delete()

		self.assertEqual(42, root.Value)

	@mark.skipif(CurrentPlatform.IsPyPy, reason="PyPy doesn't count references.")
	def test_ReferenceCounting(self) -> None:
		"""Without the cyclic garbage collector, a deleted tree is freed as soon as the last reference is dropped."""
		wasEnabled = gc_isenabled()
		gc_disable()
		try:
			self.assertIsNone(_treeHoldingValue(delete=True)())
		finally:
			if wasEnabled:
				gc_enable()

	@mark.skipif(CurrentPlatform.IsPyPy, reason="PyPy doesn't count references.")
	def test_ReferenceCounting_WithoutDelete(self) -> None:
		"""Without the cyclic garbage collector, a tree, which wasn't deleted, stays in memory: it has reference cycles."""
		wasEnabled = gc_isenabled()
		gc_disable()
		try:
			self.assertIsNotNone(_treeHoldingValue(delete=False)())
		finally:
			if wasEnabled:
				gc_enable()


class Loops(Testcase):
	def test_SelfLoop(self) -> None:
		root = Node(1)

		with self.assertRaises(Exception):
			root.AddChild(root)

		with self.assertRaises(Exception):
			root.Parent = root

	def test_MinimalLoop(self) -> None:
		root = Node(1)
		child = Node(2, parent=root)

		with self.assertRaises(Exception):
			child.AddChild(root)

		with self.assertRaises(Exception):
			root.Parent = child

	def test_InternalLoop(self) -> None:
		root = Node(1)
		child = Node(2, parent=root)
		grandchild = Node(3, parent=child)

		with self.assertRaises(Exception):
			grandchild.AddChild(root)

		with self.assertRaises(Exception):
			grandchild.AddChild(child)

		with self.assertRaises(Exception):
			root.Parent = grandchild

		with self.assertRaises(Exception):
			child.Parent = grandchild

	def test_SideLoop(self) -> None:
		root = Node(1)
		child = Node(2, parent=root)
		grandchild = [Node(3, parent=child), Node(4, parent=child)]

		with self.assertRaises(Exception):
			grandchild[1].AddChild(grandchild[0])

		with self.assertRaises(Exception):
			grandchild[0].Parent = grandchild[1]


class Features(Testcase):
	def test_NodeWithID(self) -> None:
		root = Node(nodeID=1)

		self.assertIs(1, root.ID)
		self.assertIs(root, root.GetNodeByID(1))
		with self.assertRaises(AttributeError):
			root.ID = "2"

	def test_NodeWithValue(self) -> None:
		root = Node(value="1")

		self.assertIs("1", root.Value)

		root.Value = "2"
		self.assertIs("2", root.Value)

	def test_KeyValuePairs(self) -> None:
		"""``in``, ``len()`` and iterating a node address its key-value-pairs, not its children."""
		root = Node(1, keyValuePairs={"key1": "value1"})
		Node(2, parent=root)
		root["key2"] = "value2"

		self.assertEqual(2, len(root))
		self.assertListEqual(["key1", "key2"], list(root))
		self.assertIn("key2", root)
		self.assertNotIn(2, root)

	def test_ChildCount(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root)]

		self.assertEqual(len(children), root.ChildCount)
		self.assertTupleEqual(tuple(children), root.Children)
		self.assertEqual(0, len(root))

	def test_Size(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root)]
		grandChildren = [
			Node(4, parent=children[0]), Node(5, parent=children[0]),
			Node(6, parent=children[1]), Node(7, parent=children[1])
		]
		grandGrandChildren = [
			Node(8, parent=grandChildren[0]),
			Node(9, parent=grandChildren[1]), Node(10, parent=grandChildren[1]),
			Node(11, parent=grandChildren[3])
		]

		size = 1 + len(children) + len(grandChildren) + len(grandGrandChildren)
		self.assertEqual(size, root.Size)

	def test_GetChildren(self) -> None:
		root = Node(1)
		children = [Node(2, parent=root), Node(3, parent=root)]

		self.assertListEqual(children, list(root.GetChildren()))
		self.assertListEqual([], list(root))

	def test_Siblings(self) -> None:
		root = Node(1)
		children = [
			Node(11, parent=root),
			Node(12, parent=root),
			Node(13, parent=root),
			Node(14, parent=root),
			Node(15, parent=root)
		]

		self.assertListEqual(children[:2] + children[3:], list(children[2].Siblings))

	def test_LeftSiblings(self) -> None:
		root = Node(1)
		children = [
			Node(11, parent=root),
			Node(12, parent=root),
			Node(13, parent=root),
			Node(14, parent=root),
			Node(15, parent=root)
		]

		self.assertListEqual(children[:2], list(children[2].LeftSiblings))

	def test_RightSiblings(self) -> None:
		root = Node(1)
		children = [
			Node(11, parent=root),
			Node(12, parent=root),
			Node(13, parent=root),
			Node(14, parent=root),
			Node(15, parent=root)
		]

		self.assertListEqual(children[3:], list(children[2].RightSiblings))

	def test_Repr(self) -> None:
		node = Node()
		nodeID = Node(nodeID=2)
		nodeValue = Node(value="2")
		nodeIDValue = Node(nodeID=2, value="2")

		_ = repr(node)
		_ = repr(nodeID)
		_ = repr(nodeValue)
		_ = repr(nodeIDValue)

		root = Node()
		node = Node(parent=root)
		nodeID = Node(nodeID=31, parent=root)
		nodeValue = Node(value="32", parent=root)
		nodeIDValue = Node(nodeID=33, value="33", parent=root)

		_ = repr(node)
		_ = repr(nodeID)
		_ = repr(nodeValue)
		_ = repr(nodeIDValue)

		root = Node(1)
		node = Node(parent=root)
		nodeID = Node(nodeID=41, parent=root)
		nodeValue = Node(value="42", parent=root)
		nodeIDValue = Node(nodeID=43, value="43", parent=root)

		_ = repr(node)
		_ = repr(nodeID)
		_ = repr(nodeValue)
		_ = repr(nodeIDValue)

	def test_Str(self) -> None:
		node = Node()
		nodeID = Node(nodeID=1)
		nodeValue = Node(value="1")
		nodeIDValue = Node(nodeID=1, value="1")

		_ = str(node)
		_ = str(nodeID)
		_ = str(nodeValue)
		_ = str(nodeIDValue)


class Iteration(Testcase):
	_root: Node
	_children: List[Node]

	def setUp(self) -> None:
		root = Node(1)
		children = [
			Node(11, parent=root),
			Node(12, parent=root),
			Node(13, parent=root),
			Node(14, parent=root),
			Node(15, parent=root)
		]
		grandChildren = [
			Node(111, parent=children[0]),
			Node(112, parent=children[0]),
			Node(121, parent=children[1]),
			Node(131, parent=children[2]),
			Node(132, parent=children[2]),
			Node(133, parent=children[2]),
			Node(141, parent=children[3]),
			Node(142, parent=children[3]),
			Node(151, parent=children[4])
		]
		grandGrandChildren = [
			Node(1111, parent=grandChildren[0]),
			Node(1121, parent=grandChildren[1]),
			Node(1122, parent=grandChildren[1]),
			Node(1311, parent=grandChildren[3]),
			Node(1312, parent=grandChildren[3]),
			Node(1321, parent=grandChildren[4]),
			Node(1331, parent=grandChildren[5]),
			Node(1421, parent=grandChildren[7]),
			Node(1422, parent=grandChildren[7]),
			Node(1511, parent=grandChildren[8])
		]
		grandGrandGrandChildren = [
			Node(13211, parent=grandGrandChildren[5]),
			Node(13212, parent=grandGrandChildren[5]),
			Node(14221, parent=grandGrandChildren[8]),
			Node(14222, parent=grandGrandChildren[8])
		]

		self._root = root
		self._children = children

	def test_Siblings(self) -> None:
		self.assertListEqual([11, 12, 14, 15], [node.ID for node in self._children[2].Siblings])

	def test_LeftSiblings(self) -> None:
		self.assertListEqual([11, 12], [node.ID for node in self._children[2].LeftSiblings])

	def test_RightSiblings(self) -> None:
		self.assertListEqual([14, 15], [node.ID for node in self._children[2].RightSiblings])

	def test_GetSiblings(self) -> None:
		self.assertListEqual([11, 12, 14, 15], [node.ID for node in self._children[2].GetSiblings()])

	def test_GetLeftSiblings(self) -> None:
		self.assertListEqual([11, 12], [node.ID for node in self._children[2].GetLeftSiblings()])

	def test_GetRightSiblings(self) -> None:
		self.assertListEqual([14, 15], [node.ID for node in self._children[2].GetRightSiblings()])

	def test_GetLeftRelatives(self) -> None:
		self.assertListEqual([
			11, 111, 1111, 112, 1121, 1122,
			12, 121,
		], [node.ID for node in self._children[2].GetLeftRelatives()])

	def test_GetRightRelatives(self) -> None:
		self.assertListEqual([
			14, 141, 142, 1421, 1422, 14221, 14222,
			15, 151, 1511
		], [node.ID for node in self._children[2].GetRightRelatives()])

	def test_IteratePreOrder(self) -> None:
		self.assertListEqual([
			1,
			11, 111, 1111, 112, 1121, 1122,
			12, 121,
			13, 131, 1311, 1312, 132, 1321, 13211, 13212, 133, 1331,
			14, 141, 142, 1421, 1422, 14221, 14222,
			15, 151, 1511
		], [node.ID for node in self._root.IteratePreOrder()])

	def test_IteratePostOrder(self) -> None:
		self.assertListEqual([
			1111, 111, 1121, 1122, 112, 11,
			121, 12,
			1311, 1312, 131, 13211, 13212, 1321, 132, 1331, 133, 13,
			141, 1421, 14221, 14222, 1422, 142, 14,
			1511, 151, 15,
			1
		], [node.ID for node in self._root.IteratePostOrder()])

	def test_IterateLevelOrder(self) -> None:
		self.assertListEqual([
			1,
			11, 12, 13, 14, 15,
			111, 112, 121, 131, 132, 133, 141, 142, 151,
			1111, 1121, 1122, 1311, 1312, 1321, 1331, 1421, 1422, 1511,
			13211, 13212, 14221, 14222,
		], [node.ID for node in self._root.IterateLevelOrder()])

	def test_IterateLeafs(self) -> None:
		self.assertListEqual([
			1111, 1121, 1122, 121, 1311, 1312, 13211, 13212, 1331, 141, 1421, 14221, 14222, 1511
		], [node.ID for node in self._root.IterateLeafs()])


class Exceptions(Testcase):
	def test_NewNodeWithWrongParent(self) -> None:
		with self.assertRaises(TypeError):
			_ = Node(parent=1)

	def test_NewNodeWithDuplicateID(self) -> None:
		root = Node(1)

		with self.assertRaises(ValueError):
			_ = Node(1, parent=root)

	def test_NewNodeWithNonIterableChildren(self) -> None:
		with self.assertRaises(TypeError):
			_ = Node(children=0)

	def test_NewNodeWithWrongChildInChildren(self) -> None:
		children = [Node(), None, Node()]
		with self.assertRaises(TypeError):
			_ = Node(children=children)

	def test_SetWrongParent(self) -> None:
		root = Node()
		child = Node(parent=root)

		with self.assertRaises(TypeError):
			child.Parent = 2

	def test_AddWrongChild(self) -> None:
		root = Node()

		with self.assertRaises(TypeError):
			root.AddChild(2)

	def test_AddWrongChildInChildren(self) -> None:
		root = Node()
		children = [Node(), None, Node()]

		with self.assertRaises(TypeError):
			root.AddChildren(children)

	def test_AddExistingChildInChildren(self) -> None:
		root = Node()
		children = [Node(), Node(parent=root), Node()]

		with self.assertRaises(AlreadyInTreeError):
			root.AddChildren(children)

	def test_SetParentWithDuplicateIDs(self) -> None:
		root = Node(1)
		root1 = Node(1)

		with self.assertRaises(ValueError):
			root1.Parent = root

	def test_GetNodeByIDNone(self) -> None:
		root = Node(1)

		with self.assertRaises(ValueError):
			root.GetNodeByID(None)

	def test_GetSiblingsOfRoot(self) -> None:
		root = Node(1)

		self.assertIsNone(root.Parent)

		with self.assertRaises(NoSiblingsError):
			_ = root.Siblings

		with self.assertRaises(NoSiblingsError):
			for _ in root.GetSiblings():
				pass

	def test_GetLeftSiblingsOfRoot(self) -> None:
		root = Node(1)

		self.assertIsNone(root.Parent)

		with self.assertRaises(NoSiblingsError):
			_ = root.LeftSiblings

		with self.assertRaises(NoSiblingsError):
			for _ in root.GetLeftSiblings():
				pass

	def test_GetRightSiblingsOfRoot(self) -> None:
		root = Node(1)

		self.assertIsNone(root.Parent)

		with self.assertRaises(NoSiblingsError):
			_ = root.RightSiblings

		with self.assertRaises(NoSiblingsError):
			for _ in root.GetRightSiblings():
				pass


class Rendering(Testcase):
	# parentID, nodeID, dict
	_TREE: Tuple[Tuple[int, int, Dict[str, float]], ...] = (
		(0, 1, {"time": 11.0}), (0, 2, {"time": 3.2}), (0, 3, {"time": 7.9}),
		(1, 4, {"time": 29.2}), (1, 5, {"time": 31.4}),
		# 2
		(3, 6, {"time": 4.1}), (3, 7, {"time": 5.6}),
		(4, 8, {"time": 19.7}),
		(5, 10, {"time": 0.6}),
		# 6
		# 7
		(8, 9, {"time": 1.1}),
		# 9
		(10, 11, {"time": 25.8}), (10, 12, {"time": 14.0}), (10, 13, {"time": 17.5}),
		# 11
		# 12
		# 13
	)

	def test_RenderDefault(self) -> None:
		print()

		root = Node(nodeID=0, value="<Root 0>", keyValuePairs={"time": 85.3})
		for parentID, childID, kvp in self._TREE:
			Node(nodeID=childID, value=f"<Node {childID}>", keyValuePairs=kvp, parent=root.GetNodeByID(parentID))

		print("=" * 40)
		rendering = root.Render()
		print(rendering, end="")

		print("=" * 40)
		rendering = root.Render(bypassMarker=" │  ", nodeMarker=" ├──", lastNodeMarker=" └──")
		print(rendering, end="")

		print("=" * 40)
		rendering = root.Render(bypassMarker="|   ", nodeMarker="o-- ", lastNodeMarker="`-- ")
		print(rendering, end="")

		print("=" * 40)

		self.assertEqual(len(self._TREE) + 2, len(rendering.split("\n")))

	def test_RenderUserdefined(self) -> None:
		print()

		def format(node: Node) -> str:
			return f"{node._id}: {node._value} - {','.join(f'{k}:{v}' for k, v in node._dict.items())}"

		root = Node(nodeID=0, value="<Root 0>", keyValuePairs={"time": 85.3}, format=format)
		for parentID, childID, kvp in self._TREE:
			Node(nodeID=childID, value=f"<Node {childID}>", keyValuePairs=kvp, parent=root.GetNodeByID(parentID), format=format)

		print("=" * 40)
		rendering = root.Render()
		print(rendering, end="")
		print("=" * 40)
		self.assertEqual(len(self._TREE) + 2, len(rendering.split("\n")))
