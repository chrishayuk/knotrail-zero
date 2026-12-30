"""Retrospective outcome audit on every late original decision with extra marks."""

import gzip
import csv
import json
import numpy as np
from base import out, util, execute, table, store
from mine import layers, codebook
from portable import scores, rules
from transfer import bit, coords
from games import replay
from assess import infer
from late import values


def main():
    rows = []
    examples = {}
    for k in range(3):
        contexts = []
        with gzip.open(util.out / f"impact-{k}.gz", "rt") as fp:
            paths = {
                (j, s): path for j, arm, s, z, path in csv.reader(fp) if arm == "5"
            }
        with gzip.open(out / f"oracle-{k}.gz", "rt") as fp:
            for tag, j, s, *rest in csv.reader(fp):
                if tag != "turn":
                    continue
                t, left, c, hits, n, a, other, va, vb, best = map(int, rest)
                if left > 8:
                    continue
                prefix = paths[j, s][: (16 + t) * 2]
                b, side = replay(
                    8, [-1 if i == 64 else i for i in bytes.fromhex(prefix)]
                )
                board = {p: v * side for p, v in b.items()}
                assert len(board) == 64 - left
                contexts.append(
                    (board, j, s, t, left, hits, a, other, va, vb, best, prefix)
                )
        raw = "".join(
            f"{bit(p for p in b if b[p] == 1)} {bit(p for p in b if b[p] == -1)}\n"
            for b, *_ in contexts
        ).encode()
        lines = execute(f"labels-{k}.gz", "inspect", k, raw)
        book = codebook(util.programs[k])
        for record, line in zip(contexts, lines, strict=True):
            b, j, s, t, left, hits, a, other, va, vb, best, prefix = record
            packed = list(map(int, line.split()))
            ms = packed[::2]
            v = dict(zip(ms, packed[1::2]))
            assert v[a] == va and v[other] == vb and max(v.values()) == best
            seq = infer(b, layers(b, book)["links"], rules)
            order = []
            for mask in [seq[1], seq[-1]]:
                z = scores(k, 8, b, 1, ms, mask)
                order.append(tuple(m for m, z0 in zip(ms, z) if z0 == z.max()))
            x, y = order
            expected = [sum(v[m] for m in choices) / len(choices) for choices in order]
            accurate = [
                sum(v[m] == best for m in choices) / len(choices) for choices in order
            ]
            delta = expected[1] - expected[0]
            rows.append(
                [
                    k,
                    j,
                    s,
                    t,
                    left,
                    int(hits == 0),
                    int(x != y),
                    best,
                    va,
                    vb,
                    *expected,
                    *accurate,
                ]
            )
            if hits == 0 and delta and len(x) == 1 and len(y) == 1:
                kind = "better" if delta > 0 else "worse"
                if kind not in examples:
                    assert values(8, b, 1, set(range(64)) - b.keys()) == v
                    examples[kind] = dict(
                        k=k,
                        key=j,
                        seat=s,
                        t=t,
                        prefix=prefix,
                        extra=coords(seq[1] ^ seq[-1], 8),
                        one=coords(bit(x), 8),
                        full=coords(bit(y), 8),
                        wdl=dict(zip(coords(bit(ms), 8), v.values())),
                    )
    assert len(rows) == 2103
    table(
        "consequence.csv",
        "history key seat t empty remote changed best old_full old_short new_short new_full short_optimal full_optimal",
        rows,
    )
    store("swings.json", json.dumps(examples, indent=1) + "\n")
    x = np.array(rows, float)
    for z in [x, x[x[:, 5] == 1]]:
        delta = z[:, 11] - z[:, 10]
        print(
            len(z),
            int(z[:, 6].sum()),
            sum(delta > 0),
            sum(delta < 0),
            z[:, 12:].sum(0),
            flush=True,
        )


if __name__ == "__main__":
    main()
