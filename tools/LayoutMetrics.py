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
Lay out the graph corpus of the layout tests and print the layout metrics as a Markdown table.

The corpus is :mod:`tests.unit.Graph.Layout.Corpus`. Each graph is laid out with each chosen node placement and edge
routing. A row shows the graph and the settings, the numbers of vertices and edges, the layout's size, its crossings,
bends and reversed edges, the total and the longest edge length, the most tracks of a channel, the pairs of routes
sharing a line, the faults, and the run time of the layout. To compare two branches, run it on each and diff the
tables.

A fault is a pair of overlapping vertex boxes, a route through a box, a route end off its box' border, or a named port
off its side.

Exit code 0: every layout was computed without a fault. Exit code 1: a layout raised an exception or has a fault.

Usage::

   python tools/LayoutMetrics.py
   python tools/LayoutMetrics.py --placement NetworkSimplex --routing Orthogonal --group real random --sizes 30 300
   python tools/LayoutMetrics.py --graph K20 StopWatch.Dependency --direction LeftToRight
"""
from argparse                       import ArgumentParser
from os                             import chdir
from pathlib                        import Path
from sys                            import exit as sys_exit, modules as sys_modules, path as sys_path
from time                           import perf_counter_ns
from typing                         import Any

REPOSITORY = Path(__file__).parent.parent
"""Root directory of the repository: the corpus' edge lists are read relative to it."""

sys_path.insert(0, str(REPOSITORY))

from pyTooling.Common               import __version__
from pyTooling.Graph                import Graph
from pyTooling.Graph.Layout         import LayoutDirection
from pyTooling.Graph.Layout.Layered import NodePlacement, EdgeRouting, LayeredLayout

from tests.unit.Graph.Layout.Corpus import corpus, crossings, bends, edgeLengths, channelTracks, boxOverlaps, \
                                           routesThroughBoxes, routeOverlaps, endsOffBorders, portsOffSides


COLUMNS = (
	"Graph", "Placement", "Routing", "V", "E", "Size", "Crossings", "Bends", "Reversed", "Length", "Longest", "Tracks",
	"Overlaps", "Faults", "Time"
)
"""Columns of the table."""


def measure(
	name: str,
	graph: Graph,
	placement: NodePlacement,
	routing: EdgeRouting,
	settings: dict[str, Any]
) -> tuple[list[str], bool]:
	"""
	Lay out a graph and measure the layout.

	:param name:      Name of the graph.
	:param graph:     The graph.
	:param placement: The node placement.
	:param routing:   The edge routing.
	:param settings:  Further keyword arguments of :class:`~pyTooling.Graph.Layout.Layered.LayeredLayout`.
	:returns:         The table row, and ``True`` if the layout was computed without a fault.
	"""
	try:
		start =    perf_counter_ns()
		layout =   LayeredLayout(nodePlacement=placement, edgeRouting=routing, **settings).Compute(graph)
		duration = (perf_counter_ns() - start) / 1e6
	except Exception as ex:
		return [name, placement.name, routing.name, f"{type(ex).__name__}: {ex}"] + [""] * (len(COLUMNS) - 4), False

	box =     layout.BoundingBox
	lengths = edgeLengths(layout)
	faults =  (
		len(boxOverlaps(layout)) + len(routesThroughBoxes(layout)) + len(endsOffBorders(layout)) +
		len(portsOffSides(layout))
	)
	row = [
		name,
		placement.name,
		routing.name,
		str(layout.PlacementCount),
		str(layout.RouteCount),
		f"{box.Width:.0f} x {box.Height:.0f}",
		str(crossings(layout)),
		str(bends(layout)),
		str(layout.ReversedEdgeCount),
		f"{sum(lengths):.0f}",
		f"{max(lengths, default=0):.0f}",
		str(max(channelTracks(layout), default=0)),
		str(len(routeOverlaps(layout))),
		str(faults),
		f"{duration:.0f} ms"
	]

	return row, faults == 0


def printTable(rows: list[list[str]]) -> None:
	"""
	Print rows as a Markdown table with aligned columns.

	:param rows: The rows, a cell per column of :data:`COLUMNS`.
	"""
	widths = [max(len(column), *(len(row[number]) for row in rows)) for number, column in enumerate(COLUMNS)]
	print("| " + " | ".join(column.ljust(width) for column, width in zip(COLUMNS, widths)) + " |")
	print("|" + "|".join("-" * (width + 2) for width in widths) + "|")
	for row in rows:
		print("| " + " | ".join(cell.ljust(width) for cell, width in zip(row, widths)) + " |")


def main() -> int:
	"""
	Parse the command line, lay out the chosen graphs and print the table.

	:returns: The exit code.
	"""
	placements = [placement.name for placement in NodePlacement]
	routings =   [routing.name for routing in EdgeRouting]
	parser =     ArgumentParser(description="Lay out the graph corpus and print the layout metrics as a Markdown table.")
	parser.add_argument("--placement", nargs="+", choices=placements, default=placements, help="Node placements.")
	parser.add_argument("--routing", nargs="+", choices=routings, default=routings, help="Edge routings.")
	parser.add_argument(
		"--direction",
		choices=[direction.name for direction in LayoutDirection],
		help="Layout direction of every graph. Default: the graph's own, else TopToBottom."
	)
	parser.add_argument("--group", nargs="+", help="Groups of the corpus, e.g. 'corner' or 'real'. Default: all.")
	parser.add_argument("--graph", nargs="+", help="Names of graphs. Default: all of the chosen groups.")
	parser.add_argument("--sizes", nargs="+", type=int, default=[5, 30, 300], help="Vertex counts of the random graphs.")
	arguments = parser.parse_args()

	chdir(REPOSITORY)

	graphs = [
		corpusGraph for corpusGraph in corpus(arguments.sizes)
		if (arguments.group is None or corpusGraph.Group in arguments.group) and
		   (arguments.graph is None or corpusGraph.Name in arguments.graph)
	]
	if len(graphs) == 0:
		print("No graph of the corpus matches the given groups and names.")
		return 1

	rows =      []
	faultless = True
	for corpusGraph in graphs:
		graph =    corpusGraph.Build()
		settings = dict(corpusGraph.Settings)
		if arguments.direction is not None:
			settings["direction"] = LayoutDirection[arguments.direction]

		for placementName in arguments.placement:
			placement = NodePlacement[placementName]
			for routingName in arguments.routing:
				row, success = measure(corpusGraph.Name, graph, placement, EdgeRouting[routingName], settings)
				rows.append(row)
				faultless = faultless and success

	print(f"pyTooling {__version__} from {Path(sys_modules[LayeredLayout.__module__].__file__).parent.parent.parent}")
	print()
	printTable(rows)

	return 0 if faultless else 1


if __name__ == "__main__":
	sys_exit(main())
