"""Post-freeze only. Compare ordinary leaders with the moves promoted by removing support."""

from journal import out, lines, cache, table, save
from score import Batch, names, raw
from inspect_pair import pair, witness
from pivotal import events
from rounds import state
from games import game, replay
from diagnose import states
from portable import parent
from compare import sym
import numpy as np
import random
import json
import gzip
import sys
from collections import Counter, defaultdict


def positions(panel):
    result = set()
    if panel == "uniform":
        rng = random.Random(679602)
        paths = []
        while len(paths) < 2048:
            path = game(8, rng, False)
            if not path:
                continue
            paths.append(path)
            for t in range(len(path) - 4, len(path) + 1):
                b, s = replay(8, path[:t])
                if len(b) >= 56:
                    result.add(state(b, s))
        save("late.json", json.dumps(paths) + "\n")
    else:
        for k in range(3):
            for h in range(4):
                for r in lines(f"panel-{k}-{h}.gz"):
                    j, a, seat, pts, path = r.split()
                    if a != "0":
                        continue
                    for t, us, x, y, ms, m in states(path, int(seat))[0]:
                        if len(ms) > 1:
                            result.add((x, y))
    from compare import options

    known = {sym(*state(witness()[1], 1))}
    for k in range(3):
        for row in lines(f"experience-{k}.gz"):
            a, b = map(int, row.split()[2:4])
            if (a | b).bit_count() >= 56:
                known.add(sym(a, b))
    for a, b in sorted(result):
        key = sym(a, b)
        if key in known:
            continue
        board = {i: 1 if a >> i & 1 else -1 for i in range(64) if (a | b) >> i & 1}
        if len(options(board, 1)) > 1:
            known.add(key)
            yield a, b


def main(panel):
    boards = list(positions(panel))
    labels = []
    for row in cache(f"{panel}.wdl.gz", "inspect", 0, raw(boards)):
        ints = list(map(int, row.split()))
        labels.append(dict(zip(ints[::2], ints[1::2], strict=True)))
    assert len(boards) == len(labels)
    save(f"{panel}.boards.gz", gzip.compress(raw(boards), mtime=0))
    observations = []
    results = []
    for k in range(3):
        data = Batch(k, boards)
        active = {
            (h, i, j): c
            for h, i, j, c in json.loads((out / f"pivotal-{k}.json").read_text())
        }
        swap = set()
        exposed = set()
        for r, h, a, d, i, j in events(data, k):
            if (h, i, j) in active and data.context[a, active[h, i, j]]:
                swap.add((r, h, d))
            if [i, j] == pair:
                exposed.add(r)
        scores = data.predictions(k)
        counts = defaultdict(Counter)
        for r, (sl, label) in enumerate(zip(data.slices(), labels, strict=True)):
            moves = data.moves[sl]
            assert moves.tolist() == sorted(label)
            val = np.array([label[m] for m in moves])

            def measure(tag, q, z):
                before = int(q.argmax())
                after = int(z.argmax())
                diff = val[after] - val[before]
                counts[tag].update(
                    n=1,
                    changed=int(before != after),
                    improved=int(diff > 0),
                    hurt=int(diff < 0),
                    optimal=int(val[after] == val.max()),
                )
                return before, after

            for a in range(1, len(names)):
                measure(names[a], scores[0, sl], scores[a, sl])
            for col, h in zip([0, 4, 5], [k, (k + 1) % 3, (k + 2) % 3], strict=True):
                q = data.z[sl, col]
                d = np.argsort(-q, kind="stable")[1]
                z = q.copy()
                if (r, h, d + sl.start) in swap:
                    z[d] = q.max() + 1
                measure(f"pivotal-source-{h}", q, z)
                if h != 1:
                    continue
                on = data.flags[sl][:, pair].all(axis=1)
                if not on.any():
                    continue
                alt = q - on * sum(parent(1, 8)[2][[22, 23]])
                top, other = measure("joint_suppression", q, alt)
                if r in exposed:
                    assert top != other
                    measure("minimal_suppression", q, alt)
                    measure("learned_minimal", q, z)
                if k == 1:
                    observations.append(
                        [
                            r,
                            64 - (boards[r][0] | boards[r][1]).bit_count(),
                            int(r in exposed),
                            moves[top],
                            moves[other],
                            val[top],
                            val[other],
                            val.max(),
                        ]
                    )
        for tag, c in counts.items():
            results.append(
                [
                    panel,
                    k,
                    tag,
                    *[c[n] for n in ["n", "changed", "improved", "hurt", "optimal"]],
                ]
            )
    table(
        f"{panel}-impact.csv",
        "family history intervention positions changes improved harmed optimal",
        results,
    )
    table(
        f"{panel}-joint.csv",
        "id empty pivotal original suppressed before after best",
        observations,
    )


if __name__ == "__main__":
    main(sys.argv[1])
