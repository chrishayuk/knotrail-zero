"""Execute exactly the same table without absolute coordinates or old links."""

import random
from math import gcd
import json
import gzip
from util import save, table
from transfer import bit, offsets, outside, colors_of
from games import load, game, evaluate, sizes
from assess import infer, levels
from loop import closure


def allowed_targets(n, empty, model):
    result = {}
    for p in empty:
        for a in range(n * n):
            if a == p:
                continue
            y, x = divmod(a, n)
            r, c = divmod(p, n)

            d = gcd(r - y, c - x)
            key = ((r - y) // d, (c - x) // d)
            result[key] = result.get(key, 0) | (1 << a)
    return [result.get((dy, dx), 0) for dy, dx, *_ in model]


def infer_bits(b, n, model, start=0, limit=None):
    full = (1 << (n * n)) - 1
    empty = set(range(n * n)) - b.keys()
    valid = allowed_targets(n, empty, model)
    occupied = bit(b)
    colors = colors_of(b)

    def derive(known):
        possible = valid.copy()
        for j, (y, x) in enumerate(offsets):
            off = outside(n, y, x)
            d = y * n + x

            def shift(mask):
                return (mask >> d if d > 0 else mask << -d) & (full ^ off)

            same = (colors[0] & shift(colors[0])) | (colors[1] & shift(colors[1]))
            present = shift(occupied)
            marked = shift(known)
            other = present & ~same
            cases = [
                off,
                full & ~(off | present),
                same & ~marked,
                other & ~marked,
                same & marked,
                other & marked,
            ]
            joined = {}
            for i, rule in enumerate(model):
                v = rule[j + 2]
                if v == 63:
                    continue
                if v not in joined:
                    joined[v] = sum(q for k, q in enumerate(cases) if v >> k & 1)
                possible[i] &= joined[v]
        claim = occupied
        for mask in possible:
            claim &= ~mask
        return claim

    if limit == 1:
        return [start, start | derive(start)]
    return closure(start, derive, occupied)


def main():
    models = [m["2048"]["links"] for m in levels()]
    assert models[0] == models[1] == models[2]
    encoded = models[0]
    rng = random.Random(674520)
    paths = []
    while len(paths) < 128:
        path = game(20, rng, False)
        if path:
            paths.append(path)
    save("extra20.gz", gzip.compress(json.dumps(paths).encode(), mtime=0))
    rows = []
    for n in sizes:
        for name, items in [
            ("random", load(n)["random"]),
            ("stress", [load(n)["stress"]]),
        ] + ([("new", paths)] if n == 20 else []):
            totals = [0] * 6
            depth = 0
            for path in items:
                b, _, changes = evaluate(n, path)
                stable = bit(b) & ~bit(changes)
                seq = infer_bits(b, n, encoded)
                if n == 8:
                    assert seq == infer(b, 0, encoded)
                depth = max(depth, len(seq) - 1)
                totals[0] += stable.bit_count()
                for idx, budget in enumerate([1, 5, 12, len(seq) - 1], 1):
                    mask = seq[min(budget, len(seq) - 1)]
                    totals[idx] += mask.bit_count()
                totals[-1] += (seq[-1] & bit(changes)).bit_count()
            rows.append([n, name, len(items), *totals, depth])
            print(rows[-1], flush=True)
    table(
        "wider.csv",
        "width sample games stable once five twelve convergence refuted depth",
        rows,
    )


if __name__ == "__main__":
    main()
