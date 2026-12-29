"""Promote one empirically successful *relationship* rather than its result."""

from itertools import permutations, combinations
import json
import numpy as np
from compose import data, bins, table, out, row_values, all_masks

plans = json.loads((out / "fit.json").read_text())
first = plans["a"]["signed"][0]


def normalize(row):
    a, op, b = row
    assert op == 2 and a % 6 == b % 6 == 0 and max(a, b) < len(bins) * 6
    return tuple(sorted([a // 6, b // 6]))


old = normalize(first)
assert all(normalize(p["signed"][0]) == old for p in plans.values())


def distance(pair):
    return min(
        sum(abs(i - j) for x, y in zip(pair, q) for i, j in zip(bins[x], bins[y]))
        for q in [old, old[::-1]]
    )


def maps(p, pair):
    i, j = pair
    return [bins[i][a] for a in p] == bins[j] or [bins[j][a] for a in p] == bins[i]


perm = [p for p in permutations(range(3)) if maps(p, old)]
assert perm
pairs = [p for p in combinations(range(len(bins)), 2) if p != old]
transfer = sorted(
    [i for i, p in enumerate(pairs) if any(maps(r, p) for r in perm)],
    key=lambda i: (distance(pairs[i]), i),
)
print("learned index permutations", perm, "library", [pairs[i] for i in transfer])
table(
    "promoted.csv",
    "order left right distance",
    [[j, *pairs[i], distance(pairs[i])] for j, i in enumerate(transfer)],
)
all_ids = np.arange(len(pairs))


def population(name):
    n, o, y, e, f = data(name)
    m = next(all_masks(f))[::6]
    first = m[old[0]] | m[old[1]]
    current = np.where(e & first, e & first, e)
    v, _ = row_values(o, y)
    chosen = v[current, np.arange(len(o))]

    def delta(test):
        mask = current & test
        return v[np.where(mask, mask, current), np.arange(len(o))] - chosen

    return np.array(
        [delta(m[i] | m[j]) for i, j in pairs]
        + [delta(row) for row in m]
        + [delta(first)],
        dtype=np.int8,
    )


def compare():
    fresh = population("fresh")
    shifted = population("shift")
    score = fresh.sum(axis=1)
    shifted_score = shifted.sum(axis=1)
    rows = []
    for k, name in enumerate("abc"):
        z = population(name)
        assert (z[-1] == 0).all()
        singles = np.arange(len(pairs), len(pairs) + len(bins))
        rng = np.random.default_rng(421100 + k)
        random = np.array(
            [rng.choice(len(pairs), len(transfer), replace=False) for _ in range(256)]
        )
        for n in [64, 256, 1024, 4096, 16000]:
            values = z[:, :n].sum(axis=1)
            best = values[all_ids].max()
            for method, ids in [
                ("unary", singles[None, :]),
                ("retained", np.array([[-1]])),
                ("full", all_ids[None, :]),
                ("random", random),
                ("promoted", np.array([transfer])),
                ("first_only", np.array([transfer[:1]])),
            ]:
                select = ids[np.arange(len(ids)), values[ids].argmax(axis=1)]
                keep = values[select] > 0
                pick = np.where(keep, select, -1)
                same = (
                    (values[pick] == best)
                    & (best > 0)
                    & (score[pick] > 0)
                    & (shifted_score[pick] > 0)
                ).mean()
                rows.append(
                    [
                        name,
                        n,
                        method,
                        ids.shape[1],
                        ids.shape[1] * n,
                        int(best),
                        round(values[pick].mean(), 3),
                        round(score[pick].mean(), 3),
                        round(shifted_score[pick].mean(), 3),
                        round(same, 4),
                        int(pick[0]) if len(pick) == 1 else "-",
                    ]
                )
    table(
        "effort.csv",
        "history observations library trials comparisons optimum train_gain fresh_gain shifted_gain best_and_transfers index",
        rows,
    )


compare()
