"""External four-empty diagnostic. No fitted code reads these moves or labels."""

import random
import json
import gzip
import numpy as np
from base import store, table
from portable import scores, marks, rules, infer_bits
from games import game, replay, capture, sizes
from compare import interval


def values(n, b, s, empty, passed=False):
    result = {}
    for a in empty:
        take = capture(b, n, a, s)
        if take:
            nxt = b | dict.fromkeys([a, *take], s)
            result[a] = -max(values(n, nxt, -s, empty - {a}).values())
    if result:
        return result
    if passed:
        return {-1: int(np.sign(sum(b.values()) * s))}
    return {-1: -max(values(n, b, -s, empty, True).values())}


def assess(n):
    rng = random.Random(676700 + n)
    results = []
    evidence = []
    while len(evidence) < 256:
        path = game(n, rng, False)
        if not path:
            continue
        b, s = replay(n, path)
        empty = set(range(n * n)) - b.keys()
        assert len(empty) == 4
        v = values(n, b, s, empty)
        evidence.append([path, v])
        if len(set(v.values())) <= 1:
            continue
        seq = marks(b, n)
        assert seq == infer_bits(b, n, rules)
        ms = sorted(v)
        target = np.array([v[m] == max(v.values()) for m in ms])
        arms = [
            (0, True),
            (seq[-1], False),
            (0, False),
            (seq[min(1, len(seq) - 1)], False),
        ]
        record = []
        for k in range(3):
            row = []
            for mark, plain in arms:
                z = scores(k, n, b, s, ms, mark, plain)
                row.append(target[z == z.max()].mean())
            record.append(row)
        results.append(record)
    store(f"exact-{n}.gz", gzip.compress(json.dumps(evidence).encode(), mtime=0))
    x = np.array(results).mean(1) * 100
    return [
        n,
        len(results),
        *x.mean(0),
        *interval((x[:, 1] - x[:, 0]).tolist()),
        *interval((x[:, 1] - x[:, 3]).tolist()),
    ]


if __name__ == "__main__":
    rows = []
    for n in sizes:
        rows.append(assess(n))
        print(rows[-1], flush=True)
    table(
        "late.csv",
        "width consequential plain selected erased once vs_plain lo hi vs_once one_lo one_hi",
        rows,
    )
