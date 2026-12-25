"""
Prototype for pyTooling issue #916 Q2: model order in the crossing reduction of the layered layout.

``ModelOrderLayout`` subclasses ``LayeredLayout`` and replaces ``_OrderRanks`` by a copy (dev, v10.9.0) with hooks.
Ingredients (class attributes, combined by :func:`variant`):

* ``_MO_PRESORT``: the ranks are sorted by model order before the first sweep (ELK ``SortByInputModelProcessor``);
  long-edge dummies get the model order of their chain's top vertex.
* ``_MO_SORTKEY``: ``True`` = sort key (barycenter, model order) for every node; ``"reals"`` = stable sort, then
  only the real vertices of each run of equal barycenters back into model order.
* ``_MO_SWAP``: transposes swap on fewer crossings (``"strict"``, today), also on equal crossings towards the model
  order (``"tie"``), or on ``crossings + w * violations`` (``"weigh"``).
* ``_MO_SELECT``: best sweep by crossings (today), by (crossings, violations) lexicographically (``"lex"``), or by
  ``crossings + w * violations`` (``"weigh"``; Domroes & von Hanxleden 2022, section 3.5; ELK
  ``considerModelOrder.crossingCounterNodeInfluence`` / ``...PortInfluence``).
* ``_MO_ENFORCE``: real vertices of a rank never leave their model order (Domroes, Riepe, von Hanxleden 2023,
  section 5.2; ELK ``crossingMinimization.forceNodeModelOrder``).
* ``_MO_POLISH``: after the search, the declared order is a candidate, and neighbours are swapped towards the model
  order while (crossings, violations) gets smaller lexicographically; never adds a crossing.

Order violations: ``V`` = inversions of real vertices per rank (Kendall tau distance against the declaration order,
summed over the ranks); ``E`` = inversions of each real vertex' edges towards the next rank against the edge order.
Crossings: ``LayeredLayout._CountCrossings`` (straight lines between neighbouring ranks).

Run with ``PYTHONPATH=<pyTooling checkout>``; the checkout is not changed.
"""
from pyTooling.Graph.Layout.Layered import LayeredLayout

#: Context handed from ``_LayoutComponent`` to ``_OrderRanks`` (number of real vertices) and the recorded statistics.
CTX = {"count": None, "stats": []}


def countViolations(ranks, lowerEnds, endAt, count):
	"""Return (V, E): vertex order inversions per rank, edge order inversions per real vertex."""
	vertex = 0
	for rank in ranks:
		real = [node for node in rank if node < count]
		for i in range(len(real)):
			for j in range(i + 1, len(real)):
				if real[i] > real[j]:
					vertex += 1

	edge = 0
	for node in range(count):
		ends = sorted(lowerEnds[node])          # segment numbers follow the chain (= edge) order
		for i in range(len(ends)):
			for j in range(i + 1, len(ends)):
				if endAt[ends[i]] > endAt[ends[j]]:
					edge += 1

	return vertex, edge


class ModelOrderLayout(LayeredLayout):
	_MO_PRESORT = False
	_MO_SORTKEY = False
	_MO_SWAP =    "strict"
	_MO_SELECT =  "crossings"
	_MO_ENFORCE = False
	_MO_POLISH =  False
	_MO_WEIGHT =  0.0

	def _LayoutComponent(self, nodes, edges, *args, **kwargs):
		CTX["count"] = len(nodes)
		return super()._LayoutComponent(nodes, edges, *args, **kwargs)

	@classmethod
	def _OrderRanks(cls, ranks, upperEnds, lowerEnds, portRanks, around, sweeps, nodePaths):
		weight =   cls._MO_WEIGHT
		count =    CTX["count"]
		presort =  cls._MO_PRESORT
		sortKey =  cls._MO_SORTKEY
		swapRule = cls._MO_SWAP       # "strict" | "tie" | "weigh"
		select =   cls._MO_SELECT     # "crossings" | "lex" | "weigh"
		enforced = cls._MO_ENFORCE
		polished = cls._MO_POLISH

		# --- model order key of each node ------------------------------------------------------------------------------
		# Owner of each end: end 2n is at the upper node of segment n, end 2n+1 at the lower node.
		owner = {}
		for node, ends in enumerate(lowerEnds):
			for end in ends:
				owner[end - 1] = node
		for node, ends in enumerate(upperEnds):
			for end in ends:
				owner[end + 1] = node

		def chainTop(node):
			"""Walk up a dummy chain to its real (top) node; return (top, first segment number)."""
			segment = None
			while node >= count and len(upperEnds[node]) > 0:
				end =     upperEnds[node][0]
				segment = end // 2
				node =    owner[end]
			return node, segment

		moKey = []
		for node in range(len(upperEnds)):
			if node < count:
				moKey.append((node, -1))
			else:
				top, segment = chainTop(node)
				moKey.append((top + 0.5, segment if segment is not None else 0))

		# --- copy of LayeredLayout._OrderRanks (dev) with hooks ------------------------------------------------------
		position = [0] * len(upperEnds)
		size =     [0] * len(upperEnds)
		endAt =    list(portRanks)
		for rank in ranks:
			for node in rank:
				size[node] = len(rank)

		def number(rank):
			for order, node in enumerate(rank):
				position[node] = order
				for end in upperEnds[node]:
					endAt[end + 1] = order + portRanks[end + 1]
				for end in lowerEnds[node]:
					endAt[end - 1] = order + portRanks[end - 1]

		def follow():
			for end, node, otherNode, westRank, eastRank in around:
				otherAt =        position[otherNode] / (size[otherNode] - 1) if size[otherNode] > 1 else 0.5
				nodeAt =         position[node] / (size[node] - 1) if size[node] > 1 else 0.5
				portRanks[end] = westRank if otherAt < nodeAt else eastRank
				endAt[end] =     position[node] + portRanks[end]

		if nodePaths is not None:
			raise NotImplementedError("prototype: groups laid out integrated are not covered")

		def enforce(rank):
			"""Real vertices back into model order on the slots they occupy."""
			slots = [slot for slot, node in enumerate(rank) if node < count]
			reals = sorted(rank[slot] for slot in slots)
			for slot, node in zip(slots, reals):
				rank[slot] = node

		def sort(rank, ends):
			keys = {}
			for node in rank:
				nodeEnds = ends[node]
				if len(nodeEnds) > 0:
					keys[node] = sum(endAt[end] for end in nodeEnds) / len(nodeEnds)
				else:
					keys[node] = position[node]
			if sortKey == "reals":
				# Stable sort; then, within each run of equal keys, the real vertices into model order on their slots.
				rank.sort(key=keys.__getitem__)
				start = 0
				while start < len(rank):
					end = start
					while end + 1 < len(rank) and keys[rank[end + 1]] == keys[rank[start]]:
						end += 1
					slots = [slot for slot in range(start, end + 1) if rank[slot] < count]
					reals = sorted(rank[slot] for slot in slots)
					for slot, node in zip(slots, reals):
						rank[slot] = node
					start = end + 1
			elif sortKey:
				rank.sort(key=lambda node: (keys[node], moKey[node]))
			else:
				rank.sort(key=keys.__getitem__)
			if enforced:
				enforce(rank)
			number(rank)

		def cost(crossings):
			v, e = countViolations(ranks, lowerEnds, endAt, count)
			if select == "weigh":
				return (crossings + weight * (v + e),)
			if select == "lex":
				return (crossings, v + e)
			return (crossings,)

		def pairDelta(left, right):
			"""Change of V + E, if neighbours left, right swap."""
			delta = 0
			if left < count and right < count:
				delta += 1 if left < right else -1
			# Edges from one real upper vertex to both: their order at that vertex flips.
			for leftEnd in upperEnds[left]:
				u = owner[leftEnd]
				if u >= count:
					continue
				for rightEnd in upperEnds[right]:
					if owner[rightEnd] != u:
						continue
					if endAt[leftEnd + 1] == endAt[rightEnd + 1]:
						continue
					# leftEnd's segment before rightEnd's in edge order: in order now, inverted after the swap.
					delta += 1 if leftEnd < rightEnd else -1
			return delta

		def transpose():
			for _ in range(cls._TRANSPOSE_PASSES):
				improved = False
				for rank in ranks:
					for order in range(len(rank) - 1):
						left =  rank[order]
						right = rank[order + 1]
						current = 0
						swapped = 0
						for ends in (upperEnds, lowerEnds):
							rightEnds = [endAt[end] for end in ends[right]]
							for end in ends[left]:
								leftEnd = endAt[end]
								for rightEnd in rightEnds:
									if leftEnd > rightEnd:
										current += 1
									elif leftEnd < rightEnd:
										swapped += 1

						if enforced and left < count and right < count:
							swap = False
						elif swapRule == "strict":
							swap = swapped < current
						else:
							delta = pairDelta(left, right)
							if swapRule == "weigh":
								swap = swapped + weight * delta < current - 1e-12
							else:
								swap = swapped < current or (swapped == current and delta < 0)

						if swap:
							rank[order] =     right
							rank[order + 1] = left
							improved =        True
							for node, nodeOrder in ((right, order), (left, order + 1)):
								position[node] = nodeOrder
								for end in upperEnds[node]:
									endAt[end + 1] = nodeOrder + portRanks[end + 1]
								for end in lowerEnds[node]:
									endAt[end - 1] = nodeOrder + portRanks[end - 1]
				if not improved:
					break

		def polish(order):
			"""(a') tie-breaker after the search: swap neighbours towards the model order while no crossing is added."""
			ranks[:] = [list(rank) for rank in order]
			for rank in ranks:
				number(rank)
			follow()
			crossings = cls._CountCrossings(ranks, lowerEnds, endAt)
			v, e =      countViolations(ranks, lowerEnds, endAt, count)
			current =   (crossings, v + e)
			# The declared order itself, if it is as good.
			for rank in ranks:
				rank.sort(key=moKey.__getitem__)
				number(rank)
			follow()
			crossings = cls._CountCrossings(ranks, lowerEnds, endAt)
			v, e =      countViolations(ranks, lowerEnds, endAt, count)
			if (crossings, v + e) <= current:
				current = (crossings, v + e)
				order =   [list(rank) for rank in ranks]
			ranks[:] = [list(rank) for rank in order]
			for rank in ranks:
				number(rank)
			follow()
			changed = True
			while changed:
				changed = False
				for rank in ranks:
					for slot in range(len(rank) - 1):
						left, right = rank[slot], rank[slot + 1]
						if pairDelta(left, right) >= 0:
							continue
						rank[slot], rank[slot + 1] = right, left
						number(rank)
						follow()
						crossings = cls._CountCrossings(ranks, lowerEnds, endAt)
						v, e =      countViolations(ranks, lowerEnds, endAt, count)
						if (crossings, v + e) < current:
							current = (crossings, v + e)
							changed = True
						else:
							rank[slot], rank[slot + 1] = left, right
							number(rank)
							follow()
			return [list(rank) for rank in ranks]

		for rank in ranks:
			number(rank)

		best =     None
		bestCost = None
		if presort:
			# Pre-ordering (ELK SortByInputModelProcessor): the declared order is the first candidate.
			for rank in ranks:
				rank.sort(key=moKey.__getitem__)
				number(rank)
			follow()
			best =     [list(rank) for rank in ranks]
			bestCost = cost(cls._CountCrossings(ranks, lowerEnds, endAt))

		follow()
		for rank in ranks[1:]:
			sort(rank, upperEnds)

		follow()
		c = cost(cls._CountCrossings(ranks, lowerEnds, endAt))
		if best is None or c < bestCost:
			best =     [list(rank) for rank in ranks]
			bestCost = c

		for sweep in range(sweeps):
			if bestCost[0] == 0 and (len(bestCost) == 1 or bestCost[1] == 0):
				break

			if sweep % 2 == 0:
				for rank in ranks[1:]:
					sort(rank, upperEnds)
			else:
				for rank in reversed(ranks[:-1]):
					sort(rank, lowerEnds)

			transpose()
			follow()
			c = cost(cls._CountCrossings(ranks, lowerEnds, endAt))
			if c < bestCost:
				best =     [list(rank) for rank in ranks]
				bestCost = c

		if polished:
			best = polish(best)

		# --- statistics of the returned order ----------------------------------------------------------------------
		savedPorts = list(portRanks)
		for rank in best:
			number(rank)
		follow()
		crossings = cls._CountCrossings(best, lowerEnds, endAt)
		v, e =      countViolations(best, lowerEnds, endAt, count)
		portRanks[:] = savedPorts
		CTX["stats"].append((crossings, v, e))
		return best


def variant(name, *, presort=False, sortKey=False, swap="strict", select="crossings", enforce=False, polish=False, weight=0.0):
	return type(name, (ModelOrderLayout, ), {
		"_MO_PRESORT": presort, "_MO_SORTKEY": sortKey, "_MO_SWAP": swap, "_MO_SELECT": select,
		"_MO_ENFORCE": enforce, "_MO_POLISH": polish, "_MO_WEIGHT": weight
	})


TIE = dict(sortKey="reals", swap="tie", select="lex", polish=True)

VARIANTS = {
	"today":   variant("Today"),
	"post":    variant("Post",    polish=True),
	"tie":     variant("Tie",     **TIE),
	"w01":     variant("Weigh01", sortKey="reals", swap="weigh", select="weigh", weight=0.1),
	"w05":     variant("Weigh05", sortKey="reals", swap="weigh", select="weigh", weight=0.5),
	"w2":      variant("Weigh2",  sortKey="reals", swap="weigh", select="weigh", weight=2.0),
	"enforce": variant("Enforce", presort=True, sortKey="reals", swap="tie", select="lex", enforce=True),
}

#: Ablation of the tie-breaker: one ingredient each.
ABLATION = {
	"today":       VARIANTS["today"],
	"presort":     variant("OnlyPresort", presort=True),
	"sortKey":     variant("OnlySortKey", sortKey=True),
	"swapTie":     variant("OnlySwapTie", swap="tie"),
	"selectLex":   variant("OnlySelectLex", select="lex"),
	"key+select":  variant("KeySelect", sortKey=True, select="lex"),
	"realKey":     variant("RealKey", sortKey="reals"),
	"realKey+swapTie+select+polish": variant("RealKeyAll", sortKey="reals", swap="tie", select="lex", polish=True),
	"key+select+polish": variant("KeySelectPolish", sortKey=True, select="lex", polish=True),
	"allKeys":     variant("AllKeys", presort=True, sortKey=True, swap="tie", select="lex"),
}
