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
Groups and canvases of 2D cartesian shapes, segments and groups.

The coordinates of everything inside a group are relative to the group, so moving a group changes its offset only, and
rotating a group changes its rotation only. A canvas is the root of such a tree and knows the direction of its y-axis.

.. seealso::

   :mod:`pyTooling.Cartesian2D`
      |rarr| Points, offsets, bounding boxes and segments.
   :mod:`pyTooling.Cartesian2D.Shapes`
      |rarr| Shapes a group can hold.
"""
from __future__                   import annotations

from copy                         import deepcopy
from enum                         import Enum
from re                           import Pattern, compile as re_compile
from typing                       import Any, ClassVar, Generic, Hashable, Iterable, Mapping, Optional as Nullable, \
                                         Self, Union

from pyTooling.Decorators         import export, readonly
from pyTooling.Exceptions         import EmptyError
from pyTooling.MetaClasses        import ExtendedType
from pyTooling.Common             import getFullyQualifiedName
from pyTooling.Cartesian2D        import Coordinate, Base2D, Point2D, BaseVector2D, Vector2D, Offset2D, Size2D, \
                                         BoundingBox2D, Alignment2D, Element2D, Segment2D, Cartesian2DError, \
                                         AlreadyOwnedError, GroupCycleError, NotOwnedError, NotInSameFrameError, \
                                         toSineAndCosine
from pyTooling.Cartesian2D.Shapes import Shape, Port, PortsMixin, Label, LabelsMixin, PathLabel


@export
class YAxisDirection(Enum):
	"""Direction, in which the y-coordinates of a canvas grow."""

	Up =   0  #: Y-coordinates grow upwards, as in mathematics.
	Down = 1  #: Y-coordinates grow downwards, as on a screen or in SVG.


@export
class EmptyGroupError(Cartesian2DError, EmptyError):
	"""
	The exception is raised when the bounding box of a group or canvas without children is requested.

	:mod:`pyTooling.Cartesian3D.Groups` raises it too.
	"""


@export
class Container2DMixin(metaclass=ExtendedType, mixin=True):
	"""
	Mixin-class for elements holding shapes, segments and groups: groups and canvases.

	The coordinates of the children are relative to the container.
	"""

	_children: list[Element2D]  #: Shapes, segments and groups of the container, in insertion order.

	def __init__(self, children: Nullable[Iterable[Element2D]] = None) -> None:
		"""
		Initializes the container's children.

		The children must not belong to another element. They are checked and stored here; the class using this mixin
		sets their parent as its last step, so a failing check of that class leaves them free.

		:param children:           Optional, shapes, segments and groups held by the container. Default: ``None``.
		:raises TypeError:         If parameter 'children' is not iterable.
		:raises ValueError:        If an element of parameter 'children' is None.
		:raises TypeError:         If an element of parameter 'children' is not of type
		                           :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises AlreadyOwnedError: If an element of parameter 'children' belongs to another element.
		:raises ValueError:        If an element of parameter 'children' is given twice.
		"""
		if children is not None:
			if isinstance(children, Element2D):
				ex = TypeError("Parameter 'children' is a single element, not an iterable of elements.")
				ex.add_note(f"Got type '{getFullyQualifiedName(children)}'.")
				raise ex
			elif not isinstance(children, Iterable):
				ex = TypeError("Parameter 'children' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(children)}'.")
				raise ex

		self._children = childList = []

		if children is None:
			return

		seenChildren = set()
		for child in children:
			if child is None:
				raise ValueError("An element of parameter 'children' is None.")
			elif not isinstance(child, Element2D):
				ex = TypeError("An element of parameter 'children' is not of type 'Element2D'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(child)}'.")
				raise ex
			elif child._parent is not None:
				ex = AlreadyOwnedError("Element is owned by another element already.")
				ex.add_note(f"Got {child!r} owned by {child._parent!r}.")
				raise ex from ValueError("An element of parameter 'children' belongs to another element.")
			elif child in seenChildren:
				ex = ValueError("An element of parameter 'children' is given twice.")
				ex.add_note(f"Got {child!r}.")
				raise ex

			seenChildren.add(child)
			childList.append(child)

	@readonly
	def Children(self) -> tuple[Element2D, ...]:
		"""
		Read-only property to return the shapes, segments and groups of the container (:attr:`_children`).

		:returns: A tuple containing the children, in insertion order.
		"""
		return tuple(self._children)

	@readonly
	def BoundingBox(self) -> BoundingBox2D:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing all children.

		The bounding box is in the coordinates of the children.

		:returns:                A new bounding box.
		:raises EmptyGroupError: If the container or a group inside it has no children.
		"""
		if len(self._children) == 0:
			ex = EmptyGroupError(f"{self.__class__.__name__} has no children.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		box = self._children[0].BoundingBox
		for child in self._children[1:]:
			box |= child.BoundingBox

		return box

	@readonly
	def DecoratedBoundingBox(self) -> BoundingBox2D:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing all children and their decorations.

		The bounding box is the union of the children's decorated bounding boxes, in the coordinates of the children.

		:returns:                A new bounding box.
		:raises EmptyGroupError: If the container or a group inside it has no children.
		"""
		if len(self._children) == 0:
			ex = EmptyGroupError(f"{self.__class__.__name__} has no children.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		box = self._children[0].DecoratedBoundingBox
		for child in self._children[1:]:
			box |= child.DecoratedBoundingBox

		return box

	def AddChild(self, child: Element2D) -> None:
		"""
		Add a shape, segment or group to this container.

		The child keeps its coordinates, which are relative to this container from now on.

		:param child:              The shape, segment or group to add.
		:raises ValueError:        If parameter 'child' is None.
		:raises TypeError:         If parameter 'child' is not of type :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises AlreadyOwnedError: If parameter 'child' belongs to another element. |br|
		                           Use :meth:`~pyTooling.Cartesian2D.Element2D.MoveTo` to move it between groups.
		:raises GroupCycleError:   If parameter 'child' is this group or one of its ancestors.
		"""
		if child is None:
			raise ValueError("Parameter 'child' is None.")
		elif not isinstance(child, Element2D):
			ex = TypeError("Parameter 'child' is not of type 'Element2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(child)}'.")
			raise ex
		elif child._parent is not None:
			ex = AlreadyOwnedError("Element is owned by another element already.")
			ex.add_note(f"Got {child!r} owned by {child._parent!r}.")
			ex.add_note("Use 'MoveTo' to move it between groups.")
			raise ex from ValueError("Parameter 'child' belongs to another element.")

		child.Parent = self

	def RemoveChild(self, child: Element2D) -> None:
		"""
		Remove a shape, segment or group from this container.

		The child keeps its coordinates, which are relative to the origin from now on.

		:param child:          The shape, segment or group to remove.
		:raises ValueError:    If parameter 'child' is None.
		:raises TypeError:     If parameter 'child' is not of type :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises NotOwnedError: If parameter 'child' isn't a child of this container.
		"""
		if child is None:
			raise ValueError("Parameter 'child' is None.")
		elif not isinstance(child, Element2D):
			ex = TypeError("Parameter 'child' is not of type 'Element2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(child)}'.")
			raise ex
		elif child._parent is not self:
			ex = NotOwnedError(f"Element isn't a child of this {self.__class__.__name__}.")
			ex.add_note(f"Got {child!r} owned by {child._parent!r}.")
			raise ex from ValueError(f"Parameter 'child' isn't a child of this {self.__class__.__name__}.")

		child.Parent = None

	def DistributeX(self, gap: Nullable[Coordinate] = None) -> None:
		"""
		Move the children along the x-axis, so the gaps between their bounding boxes are equal.

		The children are ordered by their smallest x-coordinate. The first child keeps its position. Without a gap, the
		last child keeps its position too and the gaps follow from the space between them. With fewer than three children,
		there is then nothing to distribute. With a gap, the other children follow the first one at that distance.

		:param gap:              Optional, the distance between two bounding boxes. Default: ``None``, equal gaps between
		                         the first and the last child.
		:raises TypeError:       If parameter 'gap' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'gap' is negative.
		:raises EmptyGroupError: If a group inside this container has no children.
		"""
		if gap is not None:
			if not isinstance(gap, (int, float)):
				ex = TypeError("Parameter 'gap' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(gap)}'.")
				raise ex
			elif gap < 0:
				ex = ValueError("Parameter 'gap' is negative.")
				ex.add_note(f"Got value '{gap}'.")
				raise ex

		if len(self._children) < (3 if gap is None else 2):
			return

		entries = []
		for child in self._children:
			box = child.BoundingBox
			entries.append((box._minX, box._maxX, child))

		for child, distance in self._ComputeDistribution(entries, gap):
			child.Move(Offset2D(distance, 0))

	def DistributeY(self, gap: Nullable[Coordinate] = None) -> None:
		"""
		Move the children along the y-axis, so the gaps between their bounding boxes are equal.

		The children are ordered by their smallest y-coordinate. The first child keeps its position. Without a gap, the
		last child keeps its position too and the gaps follow from the space between them. With fewer than three children,
		there is then nothing to distribute. With a gap, the other children follow the first one at that distance.

		:param gap:              Optional, the distance between two bounding boxes. Default: ``None``, equal gaps between
		                         the first and the last child.
		:raises TypeError:       If parameter 'gap' is not of type :class:`float` or :class:`int`.
		:raises ValueError:      If parameter 'gap' is negative.
		:raises EmptyGroupError: If a group inside this container has no children.
		"""
		if gap is not None:
			if not isinstance(gap, (int, float)):
				ex = TypeError("Parameter 'gap' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(gap)}'.")
				raise ex
			elif gap < 0:
				ex = ValueError("Parameter 'gap' is negative.")
				ex.add_note(f"Got value '{gap}'.")
				raise ex

		if len(self._children) < (3 if gap is None else 2):
			return

		entries = []
		for child in self._children:
			box = child.BoundingBox
			entries.append((box._minY, box._maxY, child))

		for child, distance in self._ComputeDistribution(entries, gap):
			child.Move(Offset2D(0, distance))

	@staticmethod
	def _ComputeDistribution(
		entries: list[tuple[Coordinate, Coordinate, Element2D]],
		gap: Nullable[Coordinate]
	) -> list[tuple[Element2D, Coordinate]]:
		"""
		Compute how far the children move along an axis, so the gaps between their bounding boxes are equal.

		:param entries: Smallest coordinate, largest coordinate and child, for each child.
		:param gap:     The distance between two bounding boxes, or ``None`` for equal gaps between the first and last
		                child.
		:returns:       A list containing a 2-tuple for each child to move: the child and the distance to move it by, in the
		                children's order along the axis.
		"""
		entries.sort(key=lambda entry: entry[0])
		first = entries[0]
		if gap is None:
			last =  entries[-1]
			gap =   (last[1] - first[0] - sum(high - low for low, high, _ in entries)) / (len(entries) - 1)
			moved = entries[1:-1]
		else:
			moved = entries[1:]

		distances = []
		position =  first[1] + gap
		for low, high, child in moved:
			distances.append((child, position - low))
			position += high - low + gap

		return distances


@export
class Group2D(Element2D[Coordinate], Container2DMixin, LabelsMixin, PortsMixin, Generic[Coordinate]):
	"""
	A group holds shapes, segments and other groups at an offset, rotated by an angle.

	The coordinates of the group's children are relative to the group's origin, which is placed at :attr:`Offset` in the
	group's own frame. The children's axes are rotated by :attr:`Rotation` about the group's origin: a child's point
	``p`` is at ``R(Rotation) * p + Offset`` in the group's frame. A group without a parent is relative to the origin.

	A group can have :attr:`~pyTooling.Cartesian2D.Shapes.PortsMixin.Ports`, like a shape, so shapes composed in a group
	expose their connection points at the group. A port's position is relative to the group's origin, in the coordinates
	of its children.

	A group can have :attr:`~pyTooling.Cartesian2D.Shapes.LabelsMixin.Labels`, like a shape. Like its ports, they are in
	the coordinates of its children, placed at the children's bounding box or at the group's origin, so they turn with a
	rotated group.

	A group can have an :attr:`Identifier`, :attr:`CSSClasses` and a :attr:`Tooltip`. The
	:class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer` writes them, so a script or a stylesheet finds the group in the
	SVG image, and a browser shows the tooltip. The other renderers ignore them.
	"""

	_NAME_PATTERN:         ClassVar[Pattern[str]] = re_compile(
		r"[A-Za-z_][A-Za-z0-9_-]*"
	)  #: Pattern of an identifier or a class name, which is valid in XML, and in a CSS selector without escaping.
	_FORBIDDEN_CHARACTERS: ClassVar[Pattern[str]] = re_compile(
		r"[\x00-\x08\x0B\x0C\x0E-\x1F\uD800-\uDFFF\uFFFE\uFFFF]"
	)  #: Pattern of a character, which XML doesn't allow in a text.

	_offset:     Offset2D[Coordinate]  #: Offset of the group's origin in the group's frame.
	_rotation:   float                 #: Angle of the children's axes in degrees, counterclockwise with the y-axis up.
	_identifier: Nullable[str]         #: Identifier of the group in an SVG image, or ``None``.
	_cssClasses: tuple[str, ...]       #: Names of the group's CSS classes in an SVG image.
	_tooltip:    Nullable[str]         #: Tooltip of the group in an SVG image, or ``None``.

	def __init__(
		self,
		offset:        Nullable[Offset2D[Coordinate]] = None,
		children:      Nullable[Iterable[Element2D[Coordinate]]] = None,
		*,
		rotation:      float = 0.0,
		labels:        Nullable[Iterable[Label[Coordinate]]] = None,
		ports:         Nullable[Iterable[Port[Coordinate]]] = None,
		identifier:    Nullable[str] = None,
		cssClasses:    Nullable[Iterable[str]] = None,
		tooltip:       Nullable[str] = None,
		value:         Any = None,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[Union[Group2D[Coordinate], Canvas2D[Coordinate]]] = None
	) -> None:
		"""
		Initializes a group at an offset and rotated by an angle, holding the given children, labels and ports.

		The group takes the children, which must not belong to another element. When parameter 'parent' can't take the
		group, the children stay free.

		:param offset:               Optional, offset of the group's origin. Default: ``None``, which places it at ``(0,
		                             0)``.
		:param children:             Optional, shapes, segments and groups held by the group. Default: ``None``.
		:param rotation:             Optional, angle of the children's axes in degrees, counterclockwise with the y-axis
		                             up, stored from 0 to less than 360. Default: ``0.0``.
		:param labels:               Optional, labels of the group. Default: ``None``, no labels.
		:param ports:                Optional, ports of the group. Default: ``None``, no ports.
		:param identifier:           Optional, identifier of the group in an SVG image, unique within the drawing. Default:
		                             ``None``, no identifier.
		:param cssClasses:           Optional, names of the group's CSS classes in an SVG image. Default: ``None``, no
		                             classes.
		:param tooltip:              Optional, tooltip of the group in an SVG image. Default: ``None``, no tooltip.
		:param value:                Optional, value of the group. Default: ``None``.
		:param keyValuePairs:        Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:               Optional, the group or canvas this group is added to. Default: ``None``, no parent.
		:raises TypeError:           If parameter 'offset' is not of type :class:`~pyTooling.Cartesian2D.Offset2D`.
		:raises TypeError:           If parameter 'children' is not iterable.
		:raises ValueError:          If an element of parameter 'children' is None.
		:raises TypeError:           If an element of parameter 'children' is not of type
		                             :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises AlreadyOwnedError:   If an element of parameter 'children' belongs to another element.
		:raises ValueError:          If an element of parameter 'children' is given twice.
		:raises ValueError:          If parameter 'rotation' is None.
		:raises TypeError:           If parameter 'rotation' is not of type :class:`float` or :class:`int`.
		:raises TypeError:           If parameter 'labels' is not iterable.
		:raises ValueError:          If an element of parameter 'labels' is None.
		:raises TypeError:           If an element of parameter 'labels' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Label`.
		:raises TypeError:           If an element of parameter 'labels' can't be a label of a group, like a
		                             :class:`~pyTooling.Cartesian2D.Shapes.PathLabel`.
		:raises AlreadyOwnedError:   If an element of parameter 'labels' belongs to another shape or group.
		:raises DuplicateLabelError: If two elements of parameter 'labels' have the same ID.
		:raises TypeError:           If parameter 'ports' is not iterable.
		:raises ValueError:          If an element of parameter 'ports' is None.
		:raises TypeError:           If an element of parameter 'ports' is not of type
		                             :class:`~pyTooling.Cartesian2D.Shapes.Port`.
		:raises AlreadyOwnedError:   If an element of parameter 'ports' belongs to another shape or group.
		:raises DuplicatePortError:  If two elements of parameter 'ports' have the same ID.
		:raises TypeError:           If parameter 'identifier' is not of type :class:`str`.
		:raises ValueError:          If parameter 'identifier' is empty.
		:raises ValueError:          If parameter 'identifier' isn't a valid identifier. |br|
		                             An identifier starts with a letter or underscore, followed by letters, digits,
		                             underscores and hyphens.
		:raises TypeError:           If parameter 'cssClasses' is a single string.
		:raises TypeError:           If parameter 'cssClasses' is not iterable.
		:raises ValueError:          If an element of parameter 'cssClasses' is None.
		:raises TypeError:           If an element of parameter 'cssClasses' is not of type :class:`str`.
		:raises ValueError:          If an element of parameter 'cssClasses' is empty.
		:raises ValueError:          If an element of parameter 'cssClasses' isn't a valid class name. |br|
		                             A class name starts with a letter or underscore, followed by letters, digits,
		                             underscores and hyphens.
		:raises ValueError:          If an element of parameter 'cssClasses' is given twice.
		:raises TypeError:           If parameter 'tooltip' is not of type :class:`str`.
		:raises ValueError:          If parameter 'tooltip' is empty.
		:raises ValueError:          If parameter 'tooltip' has a control character, which XML doesn't allow.
		:raises TypeError:           If parameter 'keyValuePairs' is not a mapping.
		:raises TypeError:           If parameter 'parent' is not of type :class:`Group2D` or :class:`Canvas2D`.
		:raises GroupCycleError:     If parameter 'parent' is inside an element of parameter 'children'.
		"""
		super().__init__(value=value, keyValuePairs=keyValuePairs, parent=parent)
		Container2DMixin.__init__(self, children)
		LabelsMixin.__init__(self, labels)
		PortsMixin.__init__(self, ports)

		if offset is not None and not isinstance(offset, Offset2D):
			ex = TypeError("Parameter 'offset' is not of type 'Offset2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(offset)}'.")
			raise ex

		if rotation is None:
			raise ValueError("Parameter 'rotation' is None.")
		elif not isinstance(rotation, (int, float)):
			ex = TypeError("Parameter 'rotation' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rotation)}'.")
			raise ex

		if identifier is not None:
			if not isinstance(identifier, str):
				ex = TypeError("Parameter 'identifier' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(identifier)}'.")
				raise ex
			elif identifier == "":
				raise ValueError("Parameter 'identifier' is empty.")
			elif self._NAME_PATTERN.fullmatch(identifier) is None:
				ex = ValueError("Parameter 'identifier' isn't a valid identifier.")
				ex.add_note(f"Got value '{identifier}'.")
				ex.add_note(
					"An identifier starts with a letter or underscore, followed by letters, digits, underscores and hyphens."
				)
				raise ex

		classNames = []
		if cssClasses is not None:
			if isinstance(cssClasses, str):
				ex = TypeError("Parameter 'cssClasses' is a single string, not an iterable of strings.")
				ex.add_note(f"Got value '{cssClasses}'.")
				raise ex
			elif not isinstance(cssClasses, Iterable):
				ex = TypeError("Parameter 'cssClasses' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(cssClasses)}'.")
				raise ex

			for className in cssClasses:
				if className is None:
					raise ValueError("An element of parameter 'cssClasses' is None.")
				elif not isinstance(className, str):
					ex = TypeError("An element of parameter 'cssClasses' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(className)}'.")
					raise ex
				elif className == "":
					raise ValueError("An element of parameter 'cssClasses' is empty.")
				elif self._NAME_PATTERN.fullmatch(className) is None:
					ex = ValueError("An element of parameter 'cssClasses' isn't a valid class name.")
					ex.add_note(f"Got value '{className}'.")
					ex.add_note(
						"A class name starts with a letter or underscore, followed by letters, digits, underscores and hyphens."
					)
					raise ex
				elif className in classNames:
					ex = ValueError("An element of parameter 'cssClasses' is given twice.")
					ex.add_note(f"Got value '{className}'.")
					raise ex

				classNames.append(className)

		if tooltip is not None:
			if not isinstance(tooltip, str):
				ex = TypeError("Parameter 'tooltip' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(tooltip)}'.")
				raise ex
			elif tooltip == "":
				raise ValueError("Parameter 'tooltip' is empty.")
			elif (match := self._FORBIDDEN_CHARACTERS.search(tooltip)) is not None:
				ex = ValueError("Parameter 'tooltip' has a control character, which XML doesn't allow.")
				ex.add_note(f"Got character {match[0]!a} at position {match.start()}.")
				raise ex

		self._offset =     Offset2D(0, 0) if offset is None else offset.Copy()
		self._rotation =   rotation % 360
		self._identifier = identifier
		self._cssClasses = tuple(classNames)
		self._tooltip =    tooltip

		for child in self._children:
			child._parent = self

		try:
			self.Parent = parent
		except GroupCycleError:
			for child in self._children:
				child._parent = None

			raise

	@property
	def Offset(self) -> Offset2D[Coordinate]:
		"""
		Property to access the offset of the group's origin in the group's frame (:attr:`_offset`).

		An assigned offset is copied, so groups never share an offset.

		:returns:           The group's offset.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`~pyTooling.Cartesian2D.Offset2D`.
		"""
		return self._offset

	@Offset.setter
	def Offset(self, offset: Offset2D[Coordinate]) -> None:
		if offset is None:
			raise ValueError("Parameter 'offset' is None.")
		elif not isinstance(offset, Offset2D):
			ex = TypeError("Parameter 'offset' is not of type 'Offset2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(offset)}'.")
			raise ex

		self._offset = offset.Copy()

	@property
	def Rotation(self) -> float:
		"""
		Property to access the angle of the children's axes (:attr:`_rotation`).

		The children are rotated by this angle about the group's origin, then moved by :attr:`Offset`. Their coordinates
		stay as they are, when the angle changes. Mirroring the group negates the angle. An assigned angle is normalized
		to the range from 0 to less than 360, e.g. ``-90`` to ``270``; a multiple of 90 rotates exactly.

		:returns:           The angle in degrees, counterclockwise with the y-axis up.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`float` or :class:`int`.
		"""
		return self._rotation

	@Rotation.setter
	def Rotation(self, rotation: float) -> None:
		if rotation is None:
			raise ValueError("Parameter 'rotation' is None.")
		elif not isinstance(rotation, (int, float)):
			ex = TypeError("Parameter 'rotation' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rotation)}'.")
			raise ex

		self._rotation = rotation % 360

	@readonly
	def Identifier(self) -> Nullable[str]:
		"""
		Read-only property to access the identifier of the group in an SVG image (:attr:`_identifier`).

		A copied group has the same identifier, but an identifier is unique within an SVG image.

		:returns: The identifier, or ``None``, if the group has no identifier.
		"""
		return self._identifier

	@readonly
	def CSSClasses(self) -> tuple[str, ...]:
		"""
		Read-only property to access the names of the group's CSS classes in an SVG image (:attr:`_cssClasses`).

		:returns: A tuple containing the class names, in the order they were given.
		"""
		return self._cssClasses

	@readonly
	def Tooltip(self) -> Nullable[str]:
		"""
		Read-only property to access the tooltip of the group in an SVG image (:attr:`_tooltip`).

		:returns: The tooltip, or ``None``, if the group has no tooltip.
		"""
		return self._tooltip

	@readonly
	def AbsoluteOffset(self) -> Offset2D[Coordinate]:
		"""
		Read-only property to return the offset of the group's origin relative to the origin.

		:attr:`Offset` is rotated by the rotations and moved by the offsets of all groups up the parent chain.

		:returns: A new 2D-offset.
		"""
		if (frame := self.Frame) is None:
			return self._offset.Copy()
		elif (rotation := frame.AbsoluteRotation) == 0:
			return self._offset + frame.AbsoluteOffset

		return self._offset._Rotated(*toSineAndCosine(rotation)) + frame.AbsoluteOffset

	@readonly
	def AbsoluteRotation(self) -> float:
		"""
		Read-only property to return the angle of the children's axes relative to the origin's axes.

		It's the sum of :attr:`Rotation` and the rotations of all groups up the parent chain, normalized to the range from
		0 to less than 360.

		:returns: The angle in degrees, counterclockwise with the y-axis up.
		"""
		frame = self.Frame
		return self._rotation if frame is None else (self._rotation + frame.AbsoluteRotation) % 360

	@readonly
	def _ChildFrame(self) -> Group2D[Coordinate]:
		"""
		Read-only property to access the frame the coordinates of this group's children are relative to: the group itself.

		:returns: This group.
		"""
		return self

	@readonly
	def ReferencePoint(self) -> Point2D[Coordinate]:
		"""
		Read-only property to return the group's origin, the positions of its ports are relative to.

		:returns: A new 2D-point ``(0, 0)``, in the coordinates of the group's children.
		"""
		return Point2D(0, 0)

	def _AcceptsLabel(self, label: Label) -> bool:
		"""
		Return whether the group can have a label of the label's class: a group has no outline for a path label.

		:param label: A label given to the group's initializer.
		:returns:     ``False`` for a :class:`~pyTooling.Cartesian2D.Shapes.PathLabel`, else ``True``.
		"""
		return not isinstance(label, PathLabel)

	def _LabelBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the bounding box an area label is placed at: the group's children rotated about the group's origin.

		:param sine:             Sine of the angle, counterclockwise with the y-axis up.
		:param cosine:           Cosine of the angle.
		:returns:                A new bounding box, in the coordinates of the group's children.
		:raises EmptyGroupError: If the group or a group inside it has no children.
		"""
		if len(self._children) == 0:
			ex = EmptyGroupError(f"{self.__class__.__name__} has no children.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		box = self._children[0]._RotatedBoundingBox(sine, cosine)
		for child in self._children[1:]:
			box |= child._RotatedBoundingBox(sine, cosine)

		return box

	@readonly
	def BoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing all children.

		The union of the children's bounding boxes is shifted by :attr:`Offset`, so the bounding box is in the group's
		frame. In a rotated group, it's the union of the boxes of the rotated children, each the smallest box of the
		child's rotated geometry: the corners of a rotated rectangle, the rotated center of a circle plus its radius.

		:returns:                A new bounding box.
		:raises EmptyGroupError: If the group or a group inside it has no children.
		"""
		if self._rotation == 0:
			return Container2DMixin.BoundingBox.fget(self) + self._offset

		return self._RotatedBoundingBox(0, 1)

	@readonly
	def DecoratedBoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing all children and their decorations.

		The union of the children's decorated bounding boxes and of the group's port markers is shifted by :attr:`Offset`,
		so the bounding box is in the group's frame. In a rotated group, the children and markers are rotated first, like
		for :attr:`BoundingBox`. The group's labels are united like its markers.

		:returns:                A new bounding box.
		:raises EmptyGroupError: If the group or a group inside it has no children.
		"""
		if self._rotation == 0:
			box = self._UniteLabelBoxes(Container2DMixin.DecoratedBoundingBox.fget(self))
			return self._UniteMarkerBoxes(box) + self._offset

		return self._RotatedDecoratedBoundingBox(0, 1)

	def _RotatedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the group's children rotated about the group's frame's
		origin.

		The children are rotated by :attr:`Rotation` plus the angle, the offset by the angle.

		:param sine:             Sine of the angle, counterclockwise with the y-axis up.
		:param cosine:           Cosine of the angle.
		:returns:                A new bounding box, in the group's frame.
		:raises EmptyGroupError: If the group or a group inside it has no children.
		"""
		if len(self._children) == 0:
			ex = EmptyGroupError(f"{self.__class__.__name__} has no children.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		groupSine, groupCosine = toSineAndCosine(self._rotation)
		childCosine = cosine * groupCosine - sine * groupSine
		childSine =   sine * groupCosine + cosine * groupSine
		box =         self._children[0]._RotatedBoundingBox(childSine, childCosine)
		for child in self._children[1:]:
			box |= child._RotatedBoundingBox(childSine, childCosine)

		return box + self._offset._Rotated(sine, cosine)

	def _RotatedDecoratedBoundingBox(self, sine: float, cosine: float) -> BoundingBox2D[float]:
		"""
		Compute the smallest axis-aligned bounding box enclosing the group's children, their decorations, the group's port
		markers and its labels rotated about the group's frame's origin.

		:param sine:             Sine of the angle, counterclockwise with the y-axis up.
		:param cosine:           Cosine of the angle.
		:returns:                A new bounding box, in the group's frame.
		:raises EmptyGroupError: If the group or a group inside it has no children.
		"""
		if len(self._children) == 0:
			ex = EmptyGroupError(f"{self.__class__.__name__} has no children.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		groupSine, groupCosine = toSineAndCosine(self._rotation)
		childCosine = cosine * groupCosine - sine * groupSine
		childSine =   sine * groupCosine + cosine * groupSine
		box =         self._children[0]._RotatedDecoratedBoundingBox(childSine, childCosine)
		for child in self._children[1:]:
			box |= child._RotatedDecoratedBoundingBox(childSine, childCosine)

		box = self._UniteRotatedLabelBoxes(box, childSine, childCosine)
		return self._UniteRotatedMarkerBoxes(box, childSine, childCosine) + self._offset._Rotated(sine, cosine)

	def _Move(self, offset: BaseVector2D[Coordinate]) -> None:
		"""
		Move the group by changing its :attr:`Offset` (inplace).

		The children keep their coordinates.

		:param offset: The 2D-vector or 2D-offset to move by.
		"""
		self._offset += offset

	def _Rotate(self, angle: float) -> None:
		"""
		Rotate the group about its frame's origin by rotating its :attr:`Offset` and adding to its :attr:`Rotation`
		(inplace).

		The children, the ports and the labels keep their coordinates.

		:param angle: The angle in degrees, counterclockwise with the y-axis up.
		"""
		self._offset =   self._offset._Rotated(*toSineAndCosine(angle))
		self._rotation = (self._rotation + angle) % 360

	def _MirrorX(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the group at a vertical axis by mirroring the x-component of its :attr:`Offset` (inplace).

		The children are mirrored at the group's origin: every x-coordinate inside the group is negated. :attr:`Rotation`
		is negated, so the mirrored children are rotated the other way.

		:param twiceAxis: Twice the x-coordinate of the axis.
		"""
		self._offset._xOffset = twiceAxis - self._offset._xOffset
		self._rotation =        -self._rotation % 360
		for child in self._children:
			child._MirrorX(0)

		self._MirrorLabelsX()
		self._MirrorPortsX()

	def _MirrorY(self, twiceAxis: Coordinate) -> None:
		"""
		Mirror the group at a horizontal axis by mirroring the y-component of its :attr:`Offset` (inplace).

		The children are mirrored at the group's origin: every y-coordinate inside the group is negated. :attr:`Rotation`
		is negated, so the mirrored children are rotated the other way.

		:param twiceAxis: Twice the y-coordinate of the axis.
		"""
		self._offset._yOffset = twiceAxis - self._offset._yOffset
		self._rotation =        -self._rotation % 360
		for child in self._children:
			child._MirrorY(0)

		self._MirrorLabelsY()
		self._MirrorPortsY()

	def _MirrorAt(self, normal: Vector2D[float], distance: float) -> None:
		"""
		Mirror the group at a line by mirroring its :attr:`Offset` like a point (inplace).

		The children are mirrored at the line through the group's origin with the same normal, in the children's
		coordinates. :attr:`Rotation` is negated, so the mirrored children are rotated the other way.

		:param normal:   The normal of the line, of length 1.
		:param distance: The signed distance of the line from the frame's origin.
		"""
		self._rotation = -self._rotation % 360
		offset =         self._offset
		factor =         2 * (normal.ScalarProduct(offset) - distance)
		offset._xOffset -= factor * normal._xOffset
		offset._yOffset -= factor * normal._yOffset
		for child in self._children:
			child._MirrorAt(normal, 0)

		self._MirrorLabelsAt(normal)
		self._MirrorPortsAt(normal)

	def _IsMirrorable(self) -> bool:
		"""
		Return whether the group can be mirrored: only if all its children can, also in nested groups.

		:returns: ``False``, if the group holds a text.
		"""
		return all(child._IsMirrorable() for child in self._children)

	def Copy(self) -> Self:
		"""
		Create a new group as a copy of this group.

		The copy holds a copy of the offset, the same rotation, a copy of each child, made by the child's ``Copy()``, and
		copies of the ports. It has the same :attr:`Identifier`, :attr:`CSSClasses` and :attr:`Tooltip`. It references the
		same :attr:`Value` and holds a shallow copy of the key-value-pairs. It has no parent.

		:returns: Copy of this group.
		"""
		return self.__class__(
			self._offset,
			(child.Copy() for child in self._children),
			rotation=self._rotation,
			labels=self._CopyLabels(),
			ports=self._CopyPorts(),
			identifier=self._identifier,
			cssClasses=self._cssClasses,
			tooltip=self._tooltip,
			value=self._value,
			keyValuePairs=self._dict
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this group for :func:`copy.copy`.

		:returns: Copy of this group.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this group for :func:`copy.deepcopy`.

		The copy holds a copy of the offset, the same rotation, deep copies of the children and ports, and deep copies of
		the :attr:`Value` and the key-value-pairs. It has the same :attr:`Identifier`, :attr:`CSSClasses` and
		:attr:`Tooltip`.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this group.
		"""
		return self.__class__(
			self._offset,
			(deepcopy(child, memo) for child in self._children),
			rotation=self._rotation,
			labels=self._DeepCopyLabels(memo),
			ports=self._DeepCopyPorts(memo),
			identifier=self._identifier,
			cssClasses=self._cssClasses,
			tooltip=self._tooltip,
			value=deepcopy(self._value, memo),
			keyValuePairs=deepcopy(self._dict, memo)
		)

	def __repr__(self) -> str:
		"""
		Returns the group's string representation.

		:returns: The string representation of the group, its offset, its rotation, if it's rotated, and its number of
		          children.
		"""
		if self._rotation == 0:
			return f"Group2D({self._offset}, children={len(self._children)})"

		return f"Group2D({self._offset}, rotation={self._rotation}, children={len(self._children)})"


@export
class Canvas2D(Base2D[Coordinate], Container2DMixin, Generic[Coordinate]):
	"""
	A canvas is the root of a drawing: it holds shapes, segments and groups, and knows the direction of its y-axis.

	The coordinates of the canvas' children are relative to the origin. A canvas has an optional :attr:`Size`; without
	one, it is open in every direction.

	As the root, it has no parent and no frame: :attr:`~pyTooling.Cartesian2D.Base2D.Parent` and
	:attr:`~pyTooling.Cartesian2D.Base2D.Frame` are always ``None``. It has no offset; its children's axes are rotated by
	:attr:`Rotation` about the origin, like those of a :class:`Group2D`.
	"""

	_direction: YAxisDirection    #: Direction, in which the y-coordinates grow.
	_size:      Nullable[Size2D]  #: Width and height of the canvas from the origin, or ``None`` for an open canvas.
	_rotation:  float             #: Angle of the children's axes in degrees, counterclockwise with the y-axis up.

	def __init__(
		self,
		direction: YAxisDirection = YAxisDirection.Up,
		size:      Nullable[Size2D[Coordinate]] = None,
		children:  Nullable[Iterable[Element2D[Coordinate]]] = None,
		*,
		rotation:  float = 0.0
	) -> None:
		"""
		Initializes a canvas with a y-axis direction, an optional size and a rotation, holding the given children.

		The canvas takes the children, which must not belong to another element.

		:param direction:          Optional, direction, in which the y-coordinates grow. Default: ``YAxisDirection.Up``.
		:param size:               Optional, width and height of the canvas, starting at the origin. Default: ``None``,
		                           which makes an open canvas.
		:param children:           Optional, shapes, segments and groups held by the canvas. Default: ``None``.
		:param rotation:           Optional, angle of the children's axes in degrees, counterclockwise with the y-axis
		                           up, stored from 0 to less than 360. Default: ``0.0``.
		:raises ValueError:        If parameter 'direction' is None.
		:raises TypeError:         If parameter 'direction' is not of type :class:`YAxisDirection`.
		:raises TypeError:         If parameter 'size' is not of type :class:`~pyTooling.Cartesian2D.Size2D`.
		:raises TypeError:         If parameter 'children' is not iterable.
		:raises ValueError:        If an element of parameter 'children' is None.
		:raises TypeError:         If an element of parameter 'children' is not of type
		                           :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises AlreadyOwnedError: If an element of parameter 'children' belongs to another element.
		:raises ValueError:        If an element of parameter 'children' is given twice.
		:raises ValueError:        If parameter 'rotation' is None.
		:raises TypeError:         If parameter 'rotation' is not of type :class:`float` or :class:`int`.
		"""
		super().__init__()
		Container2DMixin.__init__(self, children)

		if direction is None:
			raise ValueError("Parameter 'direction' is None.")
		elif not isinstance(direction, YAxisDirection):
			ex = TypeError("Parameter 'direction' is not of type 'YAxisDirection'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(direction)}'.")
			raise ex

		if size is not None and not isinstance(size, Size2D):
			ex = TypeError("Parameter 'size' is not of type 'Size2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(size)}'.")
			raise ex

		if rotation is None:
			raise ValueError("Parameter 'rotation' is None.")
		elif not isinstance(rotation, (int, float)):
			ex = TypeError("Parameter 'rotation' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rotation)}'.")
			raise ex

		self._direction = direction
		self._size =      None if size is None else size.Copy()
		self._rotation =  rotation % 360

		for child in self._children:
			child._parent = self

	@readonly
	def Direction(self) -> YAxisDirection:
		"""
		Read-only property to access the direction, in which the y-coordinates grow (:attr:`_direction`).

		:meth:`Mirror` changes it.

		:returns: The y-axis direction.
		"""
		return self._direction

	@readonly
	def Size(self) -> Nullable[Size2D[Coordinate]]:
		"""
		Read-only property to access the width and height of the canvas (:attr:`_size`).

		:returns: The canvas' size, or ``None`` for an open canvas.
		"""
		return self._size

	@property
	def Rotation(self) -> float:
		"""
		Property to access the angle of the children's axes (:attr:`_rotation`).

		The children are rotated by this angle about the origin; their coordinates stay as they are, when the angle
		changes. An assigned angle is normalized to the range from 0 to less than 360; a multiple of 90 rotates exactly.
		:meth:`Mirror` negates the angle.

		:returns:           The angle in degrees, counterclockwise with the y-axis up.
		:raises ValueError: If ``None`` is assigned.
		:raises TypeError:  If an assigned value is not of type :class:`float` or :class:`int`.
		"""
		return self._rotation

	@Rotation.setter
	def Rotation(self, rotation: float) -> None:
		if rotation is None:
			raise ValueError("Parameter 'rotation' is None.")
		elif not isinstance(rotation, (int, float)):
			ex = TypeError("Parameter 'rotation' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rotation)}'.")
			raise ex

		self._rotation = rotation % 360

	@readonly
	def AbsoluteOffset(self) -> Offset2D[Coordinate]:
		"""
		Read-only property to return the offset of the canvas' origin relative to the origin.

		:returns: A new 2D-offset ``(0, 0)``.
		"""
		return Offset2D(0, 0)

	@readonly
	def AbsoluteRotation(self) -> float:
		"""
		Read-only property to access the angle of the canvas' axes relative to the origin's axes (:attr:`_rotation`).

		As the root, it is the canvas' :attr:`Rotation`.

		:returns: The angle in degrees, counterclockwise with the y-axis up.
		"""
		return self._rotation

	@Base2D.Parent.setter
	def Parent(self, parent: None) -> None:
		ex = TypeError(f"A '{getFullyQualifiedName(self)}' has no parent.")
		ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
		raise ex

	@readonly
	def _ChildFrame(self) -> Canvas2D[Coordinate]:
		"""
		Read-only property to access the frame the coordinates of this canvas' children are relative to: the canvas itself.

		:returns: This canvas.
		"""
		return self

	@readonly
	def BoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing all children.

		Without a rotation, the bounding box is in the coordinates of the children. On a rotated canvas, it's the union of
		the boxes of the rotated children, relative to the origin, like for a rotated :class:`Group2D`.

		:returns:                A new bounding box.
		:raises EmptyGroupError: If the canvas or a group inside it has no children.
		"""
		if self._rotation == 0:
			return Container2DMixin.BoundingBox.fget(self)
		elif len(self._children) == 0:
			ex = EmptyGroupError(f"{self.__class__.__name__} has no children.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		sine, cosine = toSineAndCosine(self._rotation)
		box =          self._children[0]._RotatedBoundingBox(sine, cosine)
		for child in self._children[1:]:
			box |= child._RotatedBoundingBox(sine, cosine)

		return box

	@readonly
	def DecoratedBoundingBox(self) -> BoundingBox2D[Coordinate]:
		"""
		Read-only property to return the smallest axis-aligned bounding box enclosing all children and their decorations.

		On a rotated canvas, the children are rotated first, like for :attr:`BoundingBox`.

		:returns:                A new bounding box.
		:raises EmptyGroupError: If the canvas or a group inside it has no children.
		"""
		if self._rotation == 0:
			return Container2DMixin.DecoratedBoundingBox.fget(self)
		elif len(self._children) == 0:
			ex = EmptyGroupError(f"{self.__class__.__name__} has no children.")
			ex.add_note(f"Got {self!r}.")
			raise ex

		sine, cosine = toSineAndCosine(self._rotation)
		box =          self._children[0]._RotatedDecoratedBoundingBox(sine, cosine)
		for child in self._children[1:]:
			box |= child._RotatedDecoratedBoundingBox(sine, cosine)

		return box

	@readonly
	def TopAlignment(self) -> Alignment2D:
		"""
		Read-only property to return the alignment of the elements' top edges on this canvas.

		:returns: :attr:`Alignment2D.MaxY <pyTooling.Cartesian2D.Alignment2D.MaxY>`, if the y-axis points up, else
		          :attr:`Alignment2D.MinY <pyTooling.Cartesian2D.Alignment2D.MinY>`.
		"""
		return Alignment2D.MaxY if self._direction is YAxisDirection.Up else Alignment2D.MinY

	@readonly
	def BottomAlignment(self) -> Alignment2D:
		"""
		Read-only property to return the alignment of the elements' bottom edges on this canvas.

		:returns: :attr:`Alignment2D.MinY <pyTooling.Cartesian2D.Alignment2D.MinY>`, if the y-axis points up, else
		          :attr:`Alignment2D.MaxY <pyTooling.Cartesian2D.Alignment2D.MaxY>`.
		"""
		return Alignment2D.MinY if self._direction is YAxisDirection.Up else Alignment2D.MaxY

	def Top(self, element: Element2D[Coordinate]) -> Coordinate:
		"""
		Return the absolute y-coordinate of an element's top edge on this canvas.

		:param element:              An element on this canvas.
		:returns:                    The largest absolute y-coordinate of the element, if the y-axis points up, else the
		                             smallest one.
		:raises ValueError:          If parameter 'element' is None.
		:raises TypeError:           If parameter 'element' is not of type :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises NotInSameFrameError: If parameter 'element' isn't on this canvas.
		"""
		if element is None:
			raise ValueError("Parameter 'element' is None.")
		elif not isinstance(element, Element2D):
			ex = TypeError("Parameter 'element' is not of type 'Element2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			raise ex

		frame = element.Frame
		while frame is not None and frame is not self:
			frame = frame.Frame

		if frame is None:
			ex = NotInSameFrameError("Element isn't on this canvas.")
			ex.add_note(f"Got {element!r}.")
			raise ex from ValueError("Parameter 'element' isn't on this canvas.")

		box = element.AbsoluteBoundingBox
		return box._maxY if self._direction is YAxisDirection.Up else box._minY

	def Bottom(self, element: Element2D[Coordinate]) -> Coordinate:
		"""
		Return the absolute y-coordinate of an element's bottom edge on this canvas.

		:param element:              An element on this canvas.
		:returns:                    The smallest absolute y-coordinate of the element, if the y-axis points up, else the
		                             largest one.
		:raises ValueError:          If parameter 'element' is None.
		:raises TypeError:           If parameter 'element' is not of type :class:`~pyTooling.Cartesian2D.Element2D`.
		:raises NotInSameFrameError: If parameter 'element' isn't on this canvas.
		"""
		if element is None:
			raise ValueError("Parameter 'element' is None.")
		elif not isinstance(element, Element2D):
			ex = TypeError("Parameter 'element' is not of type 'Element2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			raise ex

		frame = element.Frame
		while frame is not None and frame is not self:
			frame = frame.Frame

		if frame is None:
			ex = NotInSameFrameError("Element isn't on this canvas.")
			ex.add_note(f"Got {element!r}.")
			raise ex from ValueError("Parameter 'element' isn't on this canvas.")

		box = element.AbsoluteBoundingBox
		return box._minY if self._direction is YAxisDirection.Up else box._maxY

	def Mirror(self) -> Self:
		"""
		Flip the canvas to the other y-axis direction, keeping the drawing's appearance (inplace).

		Every level of the drawing negates its y-coordinates: a group's offset relative to its parent, and every point
		relative to its group. On a canvas with a :attr:`Size`, the top level uses ``height - y`` instead, so the
		drawing stays within the canvas. A rotated canvas negates its :attr:`Rotation`, and moves its children, so the
		height is added along the y-axis of the drawn area.

		:returns: The canvas itself.
		"""
		height = 0 if self._size is None else self._size._height
		if self._rotation == 0:
			for child in self._children:
				child._MirrorY(height)
		else:
			sine, cosine = toSineAndCosine(self._rotation)
			offset =       Offset2D(-height * sine, height * cosine)
			for child in self._children:
				child._MirrorY(0)
				child.Move(offset)

			self._rotation = -self._rotation % 360

		self._direction = YAxisDirection.Down if self._direction is YAxisDirection.Up else YAxisDirection.Up

		return self

	def Copy(self) -> Self:
		"""
		Create a new canvas as a copy of this canvas.

		The copy has the same y-axis direction and rotation, a copy of the size, and a copy of each child, made by the
		child's ``Copy()``.

		:returns: Copy of this canvas.
		"""
		return self.__class__(
			self._direction,
			self._size,
			(child.Copy() for child in self._children),
			rotation=self._rotation
		)

	def __copy__(self) -> Self:
		"""
		Returns a copy of this canvas for :func:`copy.copy`.

		:returns: Copy of this canvas.
		"""
		return self.Copy()

	def __deepcopy__(self, memo: dict[int, Any]) -> Self:
		"""
		Returns a copy of this canvas for :func:`copy.deepcopy`.

		The copy has the same y-axis direction and rotation, a copy of the size, and deep copies of the children.

		:param memo: Dictionary of objects already copied by :func:`copy.deepcopy`.
		:returns:    Copy of this canvas.
		"""
		return self.__class__(
			self._direction,
			self._size,
			(deepcopy(child, memo) for child in self._children),
			rotation=self._rotation
		)

	def __repr__(self) -> str:
		"""
		Returns the canvas' string representation.

		:returns: The string representation of the canvas, its direction, size, rotation and number of children.
		"""
		if self._rotation == 0:
			return f"Canvas2D({self._direction.name}, {self._size}, children={len(self._children)})"

		return f"Canvas2D({self._direction.name}, {self._size}, rotation={self._rotation}, children={len(self._children)})"


Element2D._PARENT_TYPE = (Group2D, Canvas2D)
Segment2D._PARENT_TYPE = (Shape, Group2D, Canvas2D)
Port._PARENT_TYPE =      (Shape, Group2D)
Port._MARKER_TYPE =      (Shape, Group2D)
Label._PARENT_TYPE =     (Shape, Group2D)
