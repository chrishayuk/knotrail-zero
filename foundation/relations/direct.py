"""Relative action scorer. Pure current-board observations and integer table sums."""

from itertools import combinations
from bisect import bisect_right


def tokens(p, move):
    # Canonical left-right orientation. The origin is the candidate landing.
    ht = [0] * 7
    marks = []
    for i, c in enumerate(map(int, p)):
        marks.append((c, ht[c], (len(p) - i) % 2))
        ht[c] += 1
    sign = 1 if move <= 3 else -1
    if move == 3 and ht > ht[::-1]:
        sign = -1
    origin = ht[move]
    out = [(0, abs(3 - move), origin), (1, abs(3 - move), len(p) // 4)]
    near = []
    for c, h, who in marks:
        x = (c - move) * sign
        y = h - origin
        t = ((x + 6) * 12 + y + 6) * 2 + who
        out.append(
            (
                2,
                move if sign == 1 else 6 - move,
                ((c if sign == 1 else 6 - c) * 6 + h) * 2 + who,
            )
        )
        out.append((3, t))
        if abs(x) <= 3 and abs(y) <= 3:
            near.append(t)
    for c, h in enumerate(ht):
        dx = (c - move) * sign
        out.append((4, dx, h - origin))
    for a, b in combinations(sorted(near), 2):
        out.append((5, a, b))
    return out


def pairs(base, ids, head, params):
    # Differences between this offer and the action that would be displaced.
    values = {m: head[m] for m in ids}
    result = []
    for m in ids:
        if m == base:
            continue
        d = [int(x) - int(y) for x, y in zip(values[m], values[base])]
        bins = [bisect_right(row, v) for row, v in zip(params, d)]
        keys = [(i, i, b, b) for i, b in enumerate(bins)]
        keys.extend(
            (i, j, bins[i], bins[j]) for i, j in combinations(range(len(bins)), 2)
        )
        result.append((m, d, keys))
    return result


def compile_policy(g):
    return (
        {tuple(k): v for k, v in g["observations"]},
        {tuple(k): v for k, v in g["pairs"]},
        g["bins"],
        g["limits"],
    )


def grade(model, p, a, mask):
    w, v, edges, limits = model
    if len(p) < 8 or len(p) > 19 or mask & 128:
        return [a] * 4, []
    ids = [m for m in (3, 2, 4, 1, 5, 0, 6) if mask >> m & 1]
    if len(ids) <= 1 or a not in ids:
        return [a] * 4, []
    heads = {}
    for m in ids:
        z = [0] * 7
        for k in tokens(p, m):
            if k in w:
                for j, u in enumerate(w[k]):
                    z[j] += u
        heads[m] = z
    proposals = []
    for m, d, ks in pairs(a, ids, heads, edges):
        proposals.append((m, [d[0], d[1], d[2], sum(v.get(k, 0) for k in ks)]))
    return select(a, proposals, limits), proposals


def select(a, ps, limits):
    out = []
    for j, threshold in enumerate(limits):
        m, z = max(ps, key=lambda r: r[1][j])
        out.append(m if z[j] > threshold else a)
    return out
