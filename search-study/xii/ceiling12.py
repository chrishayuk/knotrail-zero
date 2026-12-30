"""Exact arithmetic on endpoint score lines. Post-hoc diagnosis only."""

from fractions import Fraction as Q
import json
from collections import Counter
from xii import inputs, read, put, out, xi, pairs, cpu, record
from audit12 import truth


def feasible(g, scores):
    # Interpret stored endpoint logits as affine lines. Othello stores integer units.
    def scalar(x):
        return Q(round(x * 1e6)) if g == "o" else Q(x)

    lines = [(m, scalar(x), scalar(y) - scalar(x)) for m, x, y, _ in scores]
    possible = []
    for i, (m, x, slope) in enumerate(lines):
        lo, hi = Q(0), Q(1)
        left = right = True
        for j, (_, b, d) in enumerate(lines):
            # An earlier equal score wins a tie.
            if slope == d:
                if b > x or (b == x and j < i):
                    hi = Q(-1)
                continue
            p = (b - x) / (slope - d)
            if slope > d:
                if p > lo:
                    lo, left = p, i < j
                elif p == lo:
                    left = left and i < j
            else:
                if p < hi:
                    hi, right = p, i < j
                elif p == hi:
                    right = right and i < j
        if lo < hi or lo == hi and left and right:
            possible.append((m, lo, hi, left, right))
    return possible


def action(w, t):
    matches = [
        m for m, l, h, a, b in w if (l < t or l == t and a) and (h > t or h == t and b)
    ]
    assert len(matches) == 1
    return matches[0]


def text_ranges(w):
    return [[m, str(l), str(h), a, b] for m, l, h, a, b in w]


def panel(g):
    sample = read(out / f"{g}-challenge.gz")
    exam = read(out / f"{g}-11-exam.gz")["challenge"]
    traces = inputs(g, 11, "inspect", out / f"{g}-models9.txt", body=pairs(sample))
    changes = Counter()
    at = Counter()
    details = []
    for r, q, z in zip(sample, exam, traces, strict=True):
        _, moves, _, *scores = json.loads(z)
        values = truth(g, r)
        assert max(values.values()) == q[0] and all(values[m] == v for m, v, _ in q[1:])
        w = feasible(g, scores)
        for m, t in zip(
            moves[:5], [Q(0), Q(1), Q(1, 4), Q(1, 2), Q(3, 4)], strict=True
        ):
            assert action(w, t) == m
        ceiling = max(values[m] for m, *_ in w)
        details.append(
            dict(ranges=text_ranges(w), truth=values, ceiling=ceiling, best=q[0])
        )
        for m, l, h, a, b in w:
            if values[m] == q[0]:
                changes[l] += 1
                changes[h] -= 1
                if a:
                    at[l] += 1
                if not b:
                    at[h] -= 1
    curve = []
    count = 0
    levels = sorted(set(changes) | {Q(0), Q(1)})
    for i, t in enumerate(levels):
        curve.append([str(t), count + at[t]])
        count += changes[t]
        if i + 1 < len(levels):
            curve.append([str((t + levels[i + 1]) / 2), count])
    assert count == 0
    counts = [sum(u["best"] == u["ceiling"] for u in details), max(k for _, k in curve)]
    print(g, "local and global", counts, flush=True)
    put(out / f"{g}-ceiling.gz", dict(curve=curve, details=details, maximum=counts))


def historical():
    a = read(out / "o-history.gz")
    proof = read(xi / "address/proof-11.gz")
    roots = read(xi / "address/end.json.gz")
    rows = []
    for i in (257, 5087, 6805):
        f, m, y, *scores = a["decisions"][a["changed"].index(i)]
        path, b, c = roots[i]
        values = truth("o", [b, c, path])
        z = proof["rows"][i][0]
        assert values == dict(zip(z[::2], z[1::2]))
        w = feasible("o", scores)
        print(i, w, values)
        rows.append(
            dict(
                index=i,
                ranges=text_ranges(w),
                truth=values,
                moves=m,
                authority=y,
                values=scores,
            )
        )
    assert rows[0]["truth"] == {44: 1, 53: -1}
    assert rows[2]["truth"][11] == 1 and rows[2]["truth"][13] == -1
    assert rows[0]["ranges"][0][1] == str(Q(18301, 18976))
    assert rows[2]["ranges"][0][2] == str(Q(1488, 18976))
    put(out / "witness.json", rows)


if __name__ == "__main__":
    t = cpu()
    historical()
    for g in ("o", "c"):
        panel(g)
    record("bounds", cpu() - t)
