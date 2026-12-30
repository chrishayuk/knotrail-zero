"""Exploratory follow-up. Learn from minimal two-term reversals of the top two actions."""

from journal import save, table
from score import atoms, order, first_duel
from fit_judgement import dataset
from portable import parent
import numpy as np
import json
from itertools import combinations
from collections import defaultdict


def events(b, k):
    # Every original policy, independent of which stream supplied the visits.
    pairs = {}
    for h in range(3):
        ids = [
            (i, parent(h, 8)[2][n])
            for i, idx in enumerate(order)
            for source, kind, n in [atoms[idx]]
            if source == h and kind == "base"
        ]
        pairs[h] = [(a, w) for a, w in ids if w > 0]
    for r, sl in enumerate(b.slices()):
        if b.sizes[r] < 2:
            continue
        for col, h in zip([0, 4, 5], [k, (k + 1) % 3, (k + 2) % 3], strict=True):
            z = b.z[sl, col]
            best, other = np.argsort(-z, kind="stable")[:2]
            gap = z[best] - z[other]
            if gap <= 0:
                continue
            a = sl.start + best
            d = sl.start + other
            terms = [
                (i, w)
                for i, w in pairs[h]
                if w <= gap and b.flags[a, i] and not b.flags[d, i]
            ]
            for (i, u), (j, v) in combinations(terms, 2):
                if u + v > gap:
                    yield r, h, a, d, i, j


def learn(k):
    b, y, ids = dataset(k)
    data = defaultdict(list)
    for r, h, a, d, i, j in events(b, k):
        for c in np.flatnonzero(b.context[a, :first_duel]):
            data[h, i, j, int(c)].append((int(ids[r]), float(y[d] - y[a])))
    candidates = []
    for (h, i, j, c), items in sorted(data.items()):
        games = len(set(g for g, _ in items))
        up = sum(w > 0 for _, w in items)
        down = sum(w < 0 for _, w in items)
        effect = sum(w for _, w in items)
        merit = effect / np.sqrt(len(items) + 3)
        candidates.append([k, h, i, j, c, games, len(items), up, down, effect, merit])
    chosen = {}
    for _, h, i, j, c, g, n, up, down, effect, merit in sorted(
        candidates, key=lambda r: -r[-1]
    ):
        if g >= 5 and up > down and effect > 0:
            chosen.setdefault((h, i, j), c)
    save(
        f"pivotal-{k}.json", json.dumps([[*key, c] for key, c in chosen.items()]) + "\n"
    )
    return candidates


if __name__ == "__main__":
    table(
        "pivotal.csv",
        "history source i j gate games count better worse visit_delta merit",
        [r for k in range(3) for r in learn(k)],
    )
