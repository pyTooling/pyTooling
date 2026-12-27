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
Nudging: spreading the lines of different routes, which are on top of each other, into parallel tracks.

The router searches cheap routes, and the cheapest ones often run on the same line. Nudging moves such lines apart, as
Wybrow, Marriott and Stuckey do [#Wybrow2010]_:

* The lines of a group are ordered by the directions, in which their routes part from each other, so that moving them
  apart adds no crossing. Two routes may be on top of each other over several bends.
* A line moves only within the free space next to it, up to the next box, container's border or line.
* A line at a terminal moves only, if the terminal may slide along its side.

.. rubric:: References

.. [#Wybrow2010] M. Wybrow, K. Marriott, P. J. Stuckey: *Orthogonal Connector Routing*. GD 2009, LNCS 5849, 2010,
   pp. 219-231, :doi:`10.1007/978-3-642-11805-0_22`.
"""
from __future__                               import annotations

from bisect                                   import bisect_left, bisect_right
from functools                                import cmp_to_key
from itertools                                import permutations
from typing                                   import Hashable, Iterable, NamedTuple, Optional as Nullable

from pyTooling.MetaClasses                    import ExtendedType
from pyTooling.Graph.Layout.Router.Visibility import _Rectangle


class _Polyline(metaclass=ExtendedType, slots=True):
	"""A route of a connector or a branch of a net, whose lines may be moved."""

	number:     int                        #: The number of the connection in the order of routing.
	owner:      Hashable                   #: The key of the connection.
	points:     list[list[int]]            #: The points, each a list of x- and y-coordinate.
	startRange: Nullable[tuple[int, int]]  #: Range, in which the start slides, or ``None`` at a junction.
	endRange:   tuple[int, int]            #: Range, in which the end slides.

	def __init__(
		self,
		number:     int,
		owner:      Hashable,
		points:     Iterable[tuple[int, int]],
		startRange: Nullable[tuple[int, int]],
		endRange:   tuple[int, int]
	) -> None:
		"""
		Initializes a polyline.

		The range of a terminal is on the coordinate along its side. For a pin, both ends of the range are its coordinate.

		:param number:     The number of the connection: routes, which are the same from end to end, are ordered by it.
		:param owner:      The key of the connection.
		:param points:     The points of the polyline.
		:param startRange: Range, in which the start slides, or ``None``, if the polyline starts at a junction.
		:param endRange:   Range, in which the end slides.
		"""
		super().__init__()

		self.number =     number
		self.owner =      owner
		self.points =     [list(point) for point in points]
		self.startRange = startRange
		self.endRange =   endRange


class _Segment(NamedTuple):
	"""A line of a polyline, as it was before its group was moved."""

	position: int        #: The coordinate across the line.
	low:      int        #: The smallest coordinate along the line.
	high:     int        #: The largest coordinate along the line.
	polyline: _Polyline  #: The polyline.
	index:    int        #: The index of the line in the polyline.


class _Track(NamedTuple):
	"""The lines of one connection in a group, which share a track."""

	longest:  _Segment        #: The longest line, by which the tracks are ordered.
	segments: list[_Segment]  #: The lines.
	low:      int             #: The smallest position, at which all lines fit.
	high:     int             #: The largest position, at which all lines fit.


class _Nudger(metaclass=ExtendedType, slots=True):
	"""
	Spreads lines on top of each other into tracks.

	The coordinates are the integers of the visibility graph. *Axis* is the index of the coordinate across the lines
	handled: ``1`` for horizontal lines, which move up and down, ``0`` for vertical ones.
	"""

	_solids:     list[_Rectangle]          #: The solid boxes.
	_containers: list[_Rectangle]          #: The containers.
	_polylines:  list[_Polyline]           #: All polylines.
	_spacing:    int                       #: Distance of the tracks.
	_distance:   int                       #: Smallest distance of a moved line to a box.
	_minimum:    int                       #: Smallest length of a line.
	_stubLength: int                       #: Smallest length of a line at a terminal.
	_branches:   dict[Hashable, list[_Polyline]]  #: The polylines of the connections with more than one, by owner.

	def __init__(
		self,
		solids:     list[_Rectangle],
		containers: list[_Rectangle],
		polylines:  list[_Polyline],
		spacing:    int,
		distance:   int,
		minimum:    int,
		stubLength: int
	) -> None:
		"""
		Initializes the nudger.

		:param solids:     The solid boxes.
		:param containers: The containers.
		:param polylines:  The routes of the connectors and the branches of the nets.
		:param spacing:    Distance of the tracks.
		:param distance:   Smallest distance of a moved line to a box.
		:param minimum:    Smallest length of a line.
		:param stubLength: Smallest length of a line at a terminal.
		"""
		super().__init__()

		self._solids =     solids
		self._containers = containers
		self._polylines =  polylines
		self._spacing =    spacing
		self._distance =   distance
		self._minimum =    minimum
		self._stubLength = stubLength
		self._branches =   branches = {}
		for polyline in polylines:
			branches.setdefault(polyline.owner, []).append(polyline)

	def Nudge(self) -> None:
		"""Move the lines: the horizontal ones, the vertical ones, and the horizontal ones again."""
		for axis in (1, 0, 1):
			self._NudgeAxis(axis)

	def _NudgeAxis(self, axis: int) -> None:
		"""
		Move all horizontal or all vertical lines.

		:param axis: The index of the coordinate across the lines.
		"""
		along =    1 - axis
		segments = []
		for polyline in self._polylines:
			for index, (start, end) in enumerate(zip(polyline.points, polyline.points[1:])):
				if start[axis] == end[axis]:
					low =  min(start[along], end[along])
					high = max(start[along], end[along])
					segments.append(_Segment(start[axis], low, high, polyline, index))

		segments.sort(key=lambda segment: segment[:3])
		positions = [segment.position for segment in segments]
		for group in self._FindGroups(segments):
			self._SpreadGroup(axis, group, segments, positions)

	def _FindGroups(self, segments: list[_Segment]) -> list[list[_Segment]]:
		"""
		Find the lines of different connections, which are on top of each other, too close, or end to end.

		:param segments: All lines, sorted by their positions.
		:returns:        The lines of each group, in a list of lists.
		"""
		groups = list(range(len(segments)))

		def find(number: int) -> int:
			"""
			Nested function returning the representative of a line's group.

			:param number: The line's number.
			:returns:      The number of the group's representative.
			"""
			while groups[number] != number:
				groups[number] = groups[groups[number]]
				number =         groups[number]

			return number

		for number, segment in enumerate(segments):
			for otherNumber in range(number + 1, len(segments)):
				other =    segments[otherNumber]
				distance = other.position - segment.position
				if distance >= self._spacing:
					break
				elif segment.polyline.owner == other.polyline.owner:
					continue

				# Two lines on one position, which nearly touch end to end, look like one line.
				gap = 2 * self._spacing if distance == 0 else -1
				if other.low <= segment.high + gap and segment.low <= other.high + gap:
					groups[find(number)] = find(otherNumber)

		members: dict[int, list[_Segment]] = {}
		for number, segment in enumerate(segments):
			members.setdefault(find(number), []).append(segment)

		return [group for group in members.values() if len(group) > 1]

	def _SpreadGroup(self, axis: int, group: list[_Segment], segments: list[_Segment], positions: list[int]) -> None:
		"""
		Move the lines of a group to tracks beside each other.

		:param axis:      The index of the coordinate across the lines.
		:param group:     The lines of the group.
		:param segments:  All lines, sorted by their positions.
		:param positions: The positions of all lines.
		"""
		members = {(id(segment.polyline), segment.index) for segment in group}
		owners: dict[Hashable, list[_Segment]] = {}
		for segment in group:
			owners.setdefault(segment.polyline.owner, []).append(segment)

		tracks = []
		fixed =  []
		for ownSegments in owners.values():
			ranges =  [self._FindRange(axis, segment, members, segments, positions) for segment in ownSegments]
			longest = max(ownSegments, key=lambda segment: segment.high - segment.low)
			track =   _Track(longest, ownSegments, max(low for low, _ in ranges), min(high for _, high in ranges))
			if track.low < track.high:
				tracks.append(track)
			else:
				fixed.append(track)

		# Lines, which can't move, e.g. at pins, stay where they are, even if they are on top of each other.
		if len(fixed) > 0:
			position = fixed[0].segments[0].position
			tracks.append(_Track(fixed[0].longest, [], position, position))

		if len(tracks) < 2:
			return

		tracks.sort(key=cmp_to_key(lambda first, second: self._Compare(axis, first.longest, second.longest)))
		center = sorted(segment.position for segment in group)[len(group) // 2]
		places = self._PlaceTracks(center, tracks)
		if places is None and len(tracks) <= 4:
			# The order without crossings doesn't fit into the free space, e.g. beside a pin's line: try the other orders.
			for otherTracks in permutations(tracks):
				places = self._PlaceTracks(center, otherTracks)
				if places is not None:
					tracks = list(otherTracks)
					break

		if places is not None:
			for track, place in zip(tracks, places):
				for segment in track.segments:
					if segment.position != place:
						self._Move(axis, segment, place)

	def _FindRange(
		self,
		axis:      int,
		segment:   _Segment,
		members:   set[tuple[int, int]],
		segments:  list[_Segment],
		positions: list[int]
	) -> tuple[int, int]:
		"""
		Find the free space, within which a line may move.

		:param axis:      The index of the coordinate across the lines.
		:param segment:   The line.
		:param members:   The polyline's identity and the index of all lines in the same group.
		:param segments:  All lines, sorted by their positions.
		:param positions: The positions of all lines.
		:returns:         A 2-tuple consisting of:

		                  * The smallest position, at most the line's position.
		                  * The largest position, at least the line's position.
		"""
		position, segmentLow, segmentHigh, polyline, index = segment
		along =  1 - axis
		points = polyline.points
		last =   len(points) - 2
		low =    position
		high =   position

		# The line at a terminal slides with it, or stays; at a junction, it stays on the other branch.
		lowest =  None
		highest = None
		for terminalIndex, terminalRange in (
			(0,    polyline.startRange),
			(last, polyline.endRange)
		):
			if index == terminalIndex:
				if terminalRange is None:
					return low, high

				lowest =  terminalRange[0] if lowest is None else max(lowest, terminalRange[0])
				highest = terminalRange[1] if highest is None else min(highest, terminalRange[1])

		limits = [] if lowest is None else [(lowest, True), (highest, False)]
		for box in self._solids:
			if box[along] < segmentHigh and box[along + 2] > segmentLow:
				if box[axis + 2] <= position:
					limits.append((box[axis + 2] + self._distance, True))
				elif box[axis] >= position:
					limits.append((box[axis] - self._distance, False))

		for box in self._containers:
			if box[along] < segmentHigh and box[along + 2] > segmentLow:
				for wall in (box[axis], box[axis + 2]):
					limits.append((wall + self._distance, True) if wall < position else (wall - self._distance, False))

		# The other lines, which aren't in the group. They may have moved, so a wider range is looked at.
		reach = 8 * self._spacing
		for other in segments[bisect_left(positions, position - reach):bisect_right(positions, position + reach)]:
			if (id(other.polyline), other.index) in members:
				continue

			start =         other.polyline.points[other.index]
			end =           other.polyline.points[other.index + 1]
			otherPosition = start[axis]
			if min(start[along], end[along]) < segmentHigh and max(start[along], end[along]) > segmentLow:
				if otherPosition < position:
					limits.append((otherPosition + self._spacing, True))
				elif otherPosition > position:
					limits.append((otherPosition - self._spacing, False))

		# The lines before and behind keep their direction and a smallest length.
		for neighbour, farPoint in (
			(index - 1, index - 1),
			(index + 1, index + 2)
		):
			if 0 <= neighbour <= last:
				far =    points[farPoint][axis]
				isStub = (neighbour == 0 and polyline.startRange is not None) or neighbour == last
				length = self._stubLength if isStub else self._minimum
				limits.append((far + length, True) if far < position else (far - length, False))

		low =  max((limit for limit, isLow in limits if isLow), default=position - reach)
		high = min((limit for limit, isLow in limits if not isLow), default=position + reach)
		return min(low, position), max(high, position)

	@classmethod
	def _Compare(cls, axis: int, first: _Segment, second: _Segment) -> int:
		"""
		Compare two lines of different routes on top of each other, on which side of the other one each belongs.

		Both routes are followed in both directions to the places, where they part. If the places ask for different orders,
		the routes cross once in any case. The same place decides for all lines, which the routes have in common.

		:param axis:   The index of the coordinate across the lines.
		:param first:  The first line.
		:param second: The second line.
		:returns:      ``-1``, if the first line belongs to the smaller position, ``1`` for the larger one.
		"""
		(place, side, factor), (otherPlace, otherSide, otherFactor) = sorted((
			cls._FollowToParting(axis, first, second, 1),
			cls._FollowToParting(axis, first, second, -1)
		))
		if side != 0:
			return side
		elif otherSide != 0:
			return otherSide

		return factor if first.polyline.number > second.polyline.number else -factor

	@staticmethod
	def _FollowToParting(
		axis:      int,
		first:     _Segment,
		second:    _Segment,
		direction: int
	) -> tuple[tuple[int, int], int, int]:
		"""
		Follow two routes from lines on top of each other to the place, where they part.

		:param axis:      The index of the coordinate across the lines.
		:param first:     The line of the first route.
		:param second:    The line of the second route.
		:param direction: ``1`` to follow the lines to larger coordinates, ``-1`` to smaller ones.
		:returns:         A 3-tuple consisting of:

		                  * The point, where the routes part or end, as a 2-tuple of coordinates.
		                  * ``-1``, if the first line belongs to the smaller position, ``1`` for the larger one, ``0``, if
		                    the routes don't part.
		                  * ``1``, if a smaller position at that point is also a smaller one at the lines given, else
		                    ``-1``.
		"""
		routes = []
		for segment in (first, second):
			points = segment.polyline.points
			index =  segment.index
			step =   1 if (points[index + 1][1 - axis] > points[index][1 - axis]) is (direction > 0) else -1
			routes.append([points, index + 1 if step == 1 else index, step])

		factor = 1
		while True:
			ends =  []
			turns = []
			for points, corner, step in routes:
				ends.append(points[corner][1 - axis] * direction)
				if 0 <= corner + step < len(points):
					turns.append(1 if points[corner + step][axis] > points[corner][axis] else -1)
				else:
					turns.append(0)

			# The route turning first belongs to the side, to which it turns.
			points, corner, _ = routes[0]
			if ends[0] < ends[1]:
				return tuple(points[corner]), factor * turns[0], factor
			elif ends[0] > ends[1]:
				points, corner, _ = routes[1]
				return tuple(points[corner]), -factor * turns[1], factor
			elif turns[0] != turns[1]:
				return tuple(points[corner]), factor * (turns[0] if turns[0] != 0 else -turns[1]), factor
			elif turns[0] == 0:
				return tuple(points[corner]), 0, factor

			# Both routes turn at the same corner to the same side: one of them is the inner one on both lines.
			factor *=   -turns[0] * direction
			direction = turns[0]
			axis =      1 - axis
			for route in routes:
				route[1] += route[2]

	def _PlaceTracks(self, center: int, tracks: Iterable[_Track]) -> Nullable[list[int]]:
		"""
		Find positions for ordered tracks, each within its free space, as close as possible to the group's position.

		If the tracks don't fit, they get closer to each other, down to 0.45 times their distance.

		:param center: The group's position.
		:param tracks: The tracks, in ascending order.
		:returns:      The position of each track, in a list, or ``None``, if they don't fit.
		"""
		trackList = list(tracks)
		count =     len(trackList)
		spacing =   self._spacing
		while spacing >= 0.45 * self._spacing:
			best =     None
			bestMove = None
			for first in (center - (count - 1) * spacing // 2, center, center - (count - 1) * spacing):
				places = [min(max(first + number * spacing, track.low), track.high) for number, track in enumerate(trackList)]
				for _ in range(3):
					for number in range(1, count):
						places[number] = max(places[number], places[number - 1] + spacing)

					for number in reversed(range(count - 1)):
						places[number] = min(places[number], places[number + 1] - spacing)

					places = [min(max(place, track.low), track.high) for place, track in zip(places, trackList)]

				if all(second - first >= spacing for first, second in zip(places, places[1:])):
					move = sum(abs(place - center) for place in places)
					if bestMove is None or move < bestMove:
						best =     places
						bestMove = move

			if best is not None:
				return best

			spacing = spacing * 7 // 10

		return None

	def _Move(self, axis: int, segment: _Segment, place: int) -> None:
		"""
		Move a line, and the starts of the net's branches on it.

		The line stays, if the line before or behind it would turn around or vanish, because another line of the route has
		moved to the same track, or if the branches of a net aren't one tree afterwards.

		:param axis:    The index of the coordinate across the line.
		:param segment: The line.
		:param place:   The new position.
		"""
		position, low, high, polyline, index = segment
		points =   polyline.points
		branches = self._branches[polyline.owner]
		for farPoint in (index - 1, index + 2):
			if 0 <= farPoint < len(points):
				far = points[farPoint][axis]
				if (far - position) * (far - place) <= 0:
					return

		if len(branches) == 1:
			points[index][axis] =     place
			points[index + 1][axis] = place
			return

		along = 1 - axis
		saved = [[list(point) for point in branch.points] for branch in branches]
		for branch in branches:
			start =    branch.points[0]
			isOnLine = start[axis] == position and low <= start[along] <= high
			if branch is not polyline and branch.startRange is None and isOnLine:
				start[axis] = place

		points[index][axis] =     place
		points[index + 1][axis] = place
		if not self._IsTree(branches, saved):
			for branch, savedPoints in zip(branches, saved):
				branch.points[:] = savedPoints

	@staticmethod
	def _IsTree(branches: list[_Polyline], before: list[list[list[int]]]) -> bool:
		"""
		Check, if the branches of a net are still one tree after a line was moved.

		:param branches: The branches.
		:param before:   The points of the branches before.
		:returns:        ``True``, if no line changed its direction, and each branch starts on one before it.
		"""
		tree: list[_Rectangle] = []
		for branch, pointsBefore in zip(branches, before):
			lines = []
			for start, end, startBefore, endBefore in zip(branch.points, branch.points[1:], pointsBefore, pointsBefore[1:]):
				for axis in (0, 1):
					direction =       (end[axis] > start[axis]) - (end[axis] < start[axis])
					directionBefore = (endBefore[axis] > startBefore[axis]) - (endBefore[axis] < startBefore[axis])
					if direction != directionBefore:
						return False

				lines.append((min(start[0], end[0]), min(start[1], end[1]), max(start[0], end[0]), max(start[1], end[1])))

			x, y = branch.points[0]
			if len(tree) > 0 and not any(lowX <= x <= highX and lowY <= y <= highY for lowX, lowY, highX, highY in tree):
				return False

			tree.extend(lines)

		return True
