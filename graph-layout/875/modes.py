"""
Routing modes for the #875 pictures (prototypes by patching the checkout's methods at runtime, no change to the branch):

* "off": the dogleg step switched off (_AssignTracks never splits) - the routing of #874 / dev.
* "on":  the branch as it is (doglegs for nets of one route).
* "bus": Q2 (b) prototype - a bus is split too: the part from the shared port(s) on one track, the branches on the
         other, joined at the dogleg; junction dots on the track they belong to.

Each mode records per layout: the doglegs (nets split) and the pairs still unresolved after the track assignment.
"""
import inspect
import sys
import textwrap

WORKTREE = "/work/_worktrees/pyTooling-layout-port-crossings"
sys.path.insert(0, WORKTREE)

import pyTooling.Graph.Layout.Routing as Routing                               # noqa: E402
from pyTooling.Graph.Layout.Routing import RoutingMixin                         # noqa: E402
from pyTooling.Graph.Layout.Layered import LayeredLayout                        # noqa: E402

assert Routing.__file__.startswith(WORKTREE), Routing.__file__

_ORIGINAL = {name: RoutingMixin.__dict__[name] for name in ("_AssignTracks", "_AssignChannels", "_RouteChain")}
STATS = {"doglegs": 0, "busDoglegs": 0, "unresolved": 0, "unresolvedBus": 0}


def _function(member):
	return member.__func__ if isinstance(member, classmethod) else member


def _patched(name, replacements):
	source = inspect.getsource(_function(_ORIGINAL[name]))
	for old, new in replacements:
		assert source.count(old) == 1, (name, old)
		source = source.replace(old, new)
	namespace = {}
	exec(compile("class _Holder:\n" + source, f"<patched {name}>", "exec"), vars(Routing), namespace)
	return namespace["_Holder"].__dict__[name]


def _countingTracks(assignTracks):
	"""Wrap _AssignTracks: count doglegs and pairs, whose vertical lines still overlap/run close (Q1/Q2 numbers)."""
	function = _function(assignTracks)

	def wrapped(cls, nets, near):
		result = function(cls, nets, near)
		tracks, _, second = result
		for net, part in enumerate(second):
			if part is not None:
				STATS["doglegs"] += 1
				if len(nets[net][2]) > 1 or len(nets[net][3]) > 1:
					STATS["busDoglegs"] += 1
		for i in range(len(nets)):
			for j in range(i + 1, len(nets)):
				if tracks[i] < 0 or tracks[j] < 0 or second[i] is not None or second[j] is not None:
					continue
				a, b = (i, j) if tracks[i] < tracks[j] else (j, i)
				if not (nets[a][0] <= nets[b][1] and nets[b][0] <= nets[a][1]):
					continue
				if any(abs(t - c) < near for c in nets[a][3] for t in nets[b][2]):
					STATS["unresolved"] += 1
					if any(len(nets[k][2]) > 1 or len(nets[k][3]) > 1 for k in (a, b)):
						STATS["unresolvedBus"] += 1
		return result

	return classmethod(wrapped)


_MODES = {
	"on":  {},
	"off": {"_AssignTracks": [("split = dogleg(net)", "split = None")]},
	"bus": {
		"_AssignTracks": [
			("if net not in doglegs and len(nets[net][2]) == 1 and len(nets[net][3]) == 1:", "if net not in doglegs:"),
			("parts.append((min(tops[0], split), max(tops[0], split), tops, (split, )))",
			 "parts.append((min(tops[0], split), max(tops[-1], split), tops, (split, )))"),
			("parts.append((min(split, bottoms[0]), max(split, bottoms[0]), (split, ), bottoms))",
			 "parts.append((min(split, bottoms[0]), max(split, bottoms[-1]), (split, ), bottoms))"),
		],
		"_AssignChannels": [
			("""				for number in group:
					chainNumber, step, top, bottom, _, _ = channelSegments[number]
					tracks[chainNumber][step] =  track
					doglegs[chainNumber][step] = netDogleg
					junctions[chainNumber][step] = [
						dot for dot in dots if min(top, bottom) - 1e-6 <= dot <= max(top, bottom) + 1e-6
					]
""", """				if netDogleg is not None:
					turn = netDogleg[0]
					dots = []
					for points, flag in ((tops, False), (bottoms, True)):
						partLow =  min(*points, turn)
						partHigh = max(*points, turn)
						for coordinate in sorted({*points, turn}):
							degree = (coordinate in points) + (abs(coordinate - turn) < 1e-6)
							if partLow + 1e-6 < coordinate < partHigh - 1e-6:
								degree += 2
							elif partHigh - partLow > 1e-6:
								degree += 1
							if degree >= 3:
								dots.append((coordinate, ) if flag else coordinate)

				for number in group:
					chainNumber, step, top, bottom, _, _ = channelSegments[number]
					tracks[chainNumber][step] =  track
					doglegs[chainNumber][step] = netDogleg
					if netDogleg is None:
						junctions[chainNumber][step] = [
							dot for dot in dots if min(top, bottom) - 1e-6 <= dot <= max(top, bottom) + 1e-6
						]
					else:
						turn = netDogleg[0]
						junctions[chainNumber][step] = [
							dot for dot in dots
							if (isinstance(dot, tuple) and min(turn, bottom) - 1e-6 <= dot[0] <= max(turn, bottom) + 1e-6)
							or (not isinstance(dot, tuple) and min(top, turn) - 1e-6 <= dot <= max(top, turn) + 1e-6)
						]
""")],
		"_RouteChain": [
			("""				for dot in junctions[step]:
					dots.append((dot, track))
""", """				for dot in junctions[step]:
					if isinstance(dot, tuple):
						dots.append((dot[0], doglegs[step][1]))
					else:
						dots.append((dot, track))
""")],
	},
}


def setMode(mode):
	"""Install the methods of a mode on RoutingMixin and LayeredLayout."""
	for name, original in _ORIGINAL.items():
		replacements = _MODES[mode].get(name)
		method = original if replacements is None else _patched(name, replacements)
		if name == "_AssignTracks":
			method = _countingTracks(method)
		for cls in (RoutingMixin, LayeredLayout):
			setattr(cls, name, method)


def resetStats():
	for key in STATS:
		STATS[key] = 0
