"""Recover exact witnesses from self-play alone and test set-valued alternatives."""

from pathlib import Path
from collections import defaultdict
from itertools import product
import sys
import runpy

cap = runpy.run_path("scripts/direct-capacity.py")
root = Path("results/structure")
lab = Path("work/structure")


def data(seed):
    cases = {}
    unique = set()
    for line in Path(f"work/zero-iii/path-{seed}.txt").read_text().splitlines():
        game, s, _, *r = line.split()
        if int(game) >= 1024:
            break
        k = cap["distinct"](s)
        if k in unique:
            continue
        unique.add(k)
        cols = [c for c, b in enumerate(k) if len(b) < 6]
        n = len(cols)
        if n < 2:
            continue
        y = int(r[n])
        visits = dict(zip(cols, map(int, r[n + 1 : 2 * n + 1]), strict=True))
        scores = {int(r[j][0]): float(r[j + 1]) for j in (2 * n + 1, 2 * n + 3)}
        assert visits[y] == max(visits.values()) and sum(visits.values()) == 511
        cases[s] = (y, visits, scores)
    return cases


def options(c):
    y, v, q = c
    return (
        [y],
        [i for i in v if 5 * v[i] >= 4 * v[y]],
        [i for i in v if 2 * v[i] >= v[y]],
        sorted({y} | {i for i in q if y in q and q[i] >= q[y] - 0.10}),
    )


def single(row, target):
    return all(row[c] != row[target] for c in row if c < target)


def possible(features, boards, targets, width=480):
    for chosen in product(*targets):
        if all(single(features[s], c) for s, c in zip(boards, chosen)):
            ok = cap["feasible"](
                [(s, c, features[s]) for s, c in zip(boards, chosen)], width
            )
            assert ok is not None
            if ok:
                return True
    return False


def triples(features, labels):
    # Search directed cycles of preferences and check every proper pair
    # using the full set of legal rivals. One strict edge forces a contradiction.
    arcs = defaultdict(dict)
    for s, v in features.items():
        y = labels[s][0]
        for c in v:
            if c != y:
                arcs[v[y]].setdefault(v[c], (s, c))
    count = 0
    for u, adj in arcs.items():
        for v, (s, a) in adj.items():
            if v <= u or v not in arcs:
                continue
            for w, (t, b) in arcs[v].items():
                if w <= u or w not in arcs or u not in arcs[w]:
                    continue
                x, c = arcs[w][u]
                rows = [(k, labels[k][0], features[k]) for k in [s, t, x]]
                if len({s, t, x}) != 3 or not any(
                    r[1] > d for r, d in zip(rows, (a, b, c))
                ):
                    continue
                if all(cap["feasible"](rows[:j] + rows[j + 1 :]) for j in range(3)):
                    assert cap["feasible"](rows) is False
                    yield " ".join(
                        f"{k} {y} {r}" for (k, y, _), r in zip(rows, (a, b, c))
                    )
                    count += 1
                    if count >= 64:
                        return


def study(seed):
    labels = data(seed)
    feats = dict(zip(labels, cap["features"](labels), strict=True))
    old = cap["conflicts"](seed, ((s, d[0], feats[s]) for s, d in labels.items()))
    records = []
    for line in old:
        _, mode, s, y, a, t, b, c = line.split()
        if mode != "exact":
            continue
        assert single(feats[s], int(y)) and single(feats[t], int(b))
        tests = [
            int(possible(feats, [s, t], sets))
            for sets in zip(options(labels[s]), options(labels[t]))
        ]
        assert tests[0] == 0 and tests[1] <= tests[2]
        records.append(" ".join(map(str, [s, y, a, t, b, c, *tests])))
    print(
        "Soluble counts",
        seed,
        [sum(int(r.split()[i]) for r in records) for i in range(6, 10)],
        flush=True,
    )
    (root / f"pairs-{seed}.txt").write_text("\n".join(records) + "\n")
    cycles = list(triples(feats, labels))
    print("Minimal triples", len(cycles))
    (root / f"cycles-{seed}.txt").write_text("".join(row + "\n" for row in cycles))


if __name__ == "__main__":
    study(int(sys.argv[1]))
