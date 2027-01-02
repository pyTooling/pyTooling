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
Components: composed and parameterized drawings built from shapes and texts, like the visual of a graph's vertex.

A :class:`Component` is a model of what it shows. It computes its size before it is drawn, and is drawn as a new
:class:`~pyTooling.Cartesian2D.Groups.Group2D`, so it can be placed on a canvas any number of times.

.. hint::

   See :ref:`high-level help <STRUCT/Cartesian2D/Components>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Cartesian2D.Components.Structure`
      |rarr| A box for structured data: a header, compartments, rows and cells.
   :mod:`pyTooling.Cartesian2D.Components.Diagram`
      |rarr| Axes, grid lines, titles and a legend around a plot area.
   :mod:`pyTooling.Cartesian2D.Components.Plot`
      |rarr| The data in the plot area of a diagram.
   :mod:`pyTooling.Cartesian2D.Components.Annotation`
      |rarr| Lines in the plot area of a diagram, which mark a value or measure a distance.
   :mod:`pyTooling.Cartesian2D.Components.Style`
      |rarr| The styles of components.
   :mod:`pyTooling.Cartesian2D.Drawing`
      |rarr| The shapes, texts and styles a component is built from.
"""
from __future__                    import annotations

from typing                        import Iterable, Optional as Nullable

from pyTooling.Decorators          import export, readonly
from pyTooling.MetaClasses         import ExtendedType, abstractclass, abstractmethod
from pyTooling.Common              import getFullyQualifiedName
from pyTooling.Cartesian2D         import Element2D, Offset2D, Size2D
from pyTooling.Cartesian2D.Shapes  import Port
from pyTooling.Cartesian2D.Groups  import Group2D


@export
@abstractclass
class Component(metaclass=ExtendedType, slots=True):
	"""
	Abstract base-class of a composed and parameterized drawing.

	A component's :attr:`Size` is known before it is drawn, so a graph layout can place it. :meth:`Draw` creates a new
	group, so one component can be drawn many times.

	A derived class arranges its parts in :meth:`_Arrange`, and returns the drawn elements from :meth:`_CreateElements`.
	It sets :attr:`_size` to ``None``, when its content changes, so it is arranged again.
	"""

	_size: Nullable[Size2D[float]]  #: Size of the component, or ``None``, if it needs to be arranged.

	def __init__(self) -> None:
		"""
		Initializes a component, which needs to be arranged.
		"""
		self._size = None

	@readonly
	def Size(self) -> Size2D[float]:
		"""
		Read-only property to return the size of the component, without the half of an outline outside of it.

		It's computed from the fonts' :attr:`~pyTooling.Cartesian2D.Drawing.Font.CharacterWidth` and the elements'
		bounding boxes.

		:returns: A new size.
		"""
		if self._size is None:
			self._Arrange()

		return self._size.Copy()

	def Draw(
		self,
		offset:     Nullable[Offset2D[float]] = None,
		*,
		identifier: Nullable[str] = None,
		cssClasses: Nullable[Iterable[str]] = None,
		tooltip:    Nullable[str] = None
	) -> Group2D[float]:
		"""
		Draw the component as a new group.

		The group's coordinates are relative to the upper left corner of the component, with the y-axis pointing down. Its
		value is the component.

		:param offset:      Optional, position of the component's upper left corner. Default: ``None``, the origin.
		:param identifier:  Optional, identifier of the group in an SVG image, unique within the drawing. Default: ``None``,
		                    no identifier.
		:param cssClasses:  Optional, names of the group's CSS classes in an SVG image. Default: ``None``, no classes.
		:param tooltip:     Optional, tooltip of the group in an SVG image. Default: ``None``, no tooltip.
		:returns:           A new group without parent.
		:raises TypeError:  If parameter 'offset' is not of type :class:`~pyTooling.Cartesian2D.Offset2D`.
		:raises TypeError:  If parameter 'identifier' is not of type :class:`str`.
		:raises ValueError: If parameter 'identifier' is empty.
		:raises ValueError: If parameter 'identifier' isn't a valid identifier.
		:raises TypeError:  If parameter 'cssClasses' is a single string.
		:raises TypeError:  If parameter 'cssClasses' is not iterable.
		:raises ValueError: If an element of parameter 'cssClasses' is None.
		:raises TypeError:  If an element of parameter 'cssClasses' is not of type :class:`str`.
		:raises ValueError: If an element of parameter 'cssClasses' is empty.
		:raises ValueError: If an element of parameter 'cssClasses' isn't a valid class name.
		:raises ValueError: If an element of parameter 'cssClasses' is given twice.
		:raises TypeError:  If parameter 'tooltip' is not of type :class:`str`.
		:raises ValueError: If parameter 'tooltip' is empty.
		:raises ValueError: If parameter 'tooltip' has a control character, which XML doesn't allow.
		"""
		if offset is not None and not isinstance(offset, Offset2D):
			ex = TypeError("Parameter 'offset' is not of type 'Offset2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(offset)}'.")
			raise ex

		if self._size is None:
			self._Arrange()

		return Group2D(
			offset,
			self._CreateElements(),
			ports=self._CreatePorts(),
			identifier=identifier,
			cssClasses=cssClasses,
			tooltip=tooltip,
			value=self
		)

	@abstractmethod
	def _Arrange(self) -> None:
		"""
		Compute the size of the component (:attr:`_size`), and the positions of its parts.
		"""

	@abstractmethod
	def _CreateElements(self) -> Iterable[Element2D[float]]:
		"""
		Create the drawn shapes, texts and groups of the arranged component.

		:returns: New elements without parent, from back to front.
		"""

	def _CreatePorts(self) -> Iterable[Port[float]]:
		"""
		Create the ports, at which lines start and end.

		:returns: New ports without parent. By default, a component has no ports.
		"""
		return ()
