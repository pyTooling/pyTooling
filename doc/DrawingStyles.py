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
Lines, areas and fonts shared by the drawings of this documentation.

Lines and texts have the text color of the page, so a drawing fits a light and a dark page.

A drawing imports them by name:

.. code-block:: ReST

   .. pytooling:canvas::

      from DrawingStyles import INK, LINE, TEXT_FONT

      Rectangle(Point2D(0, 0), Point2D(40, 0), Point2D(40, 20), Point2D(0, 20), stroke=LINE, parent=canvas)
      Text(Point2D(20, 7), "a", alignment=TextAlignment.Center, font=TEXT_FONT, fill=INK, parent=canvas)
"""
from pyTooling.Cartesian2D.Drawing import CurrentColor, Fill, Font, LineStyle, RGBAColor, Stroke


__all__ = [
	"LINE", "DASHED_LINE", "INK", "AREA", "ACCENT", "ACCENT_LINE", "ACCENT_FILL", "TEXT_FONT", "SMALL_FONT"
]

LINE = Stroke(1, CurrentColor())
"""Outline of a shape, or a line."""

DASHED_LINE = Stroke(1, CurrentColor(), LineStyle.Dashed)
"""Auxiliary line, or the outline of a group."""

INK = Fill(CurrentColor())
"""Color of texts and filled shapes."""

AREA = Fill(RGBAColor(70, 130, 180, 0.3))
"""Translucent blue area of a shape."""

ACCENT = RGBAColor(230, 120, 30)
"""Orange, for the part of a drawing a text is about."""

ACCENT_LINE = Stroke(1, ACCENT)
"""Outline of a shape, or a line, in the accent color."""

ACCENT_FILL = Fill(ACCENT)
"""Color of texts and filled shapes in the accent color."""

TEXT_FONT = Font("sans-serif", 10)
"""Font of texts in shapes."""

SMALL_FONT = Font("sans-serif", 9)
"""Font of annotations."""
