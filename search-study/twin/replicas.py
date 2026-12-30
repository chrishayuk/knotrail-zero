"""Re-run Direct on the shared panel across all three Othello fitting histories."""

from shared import out, table, write
from ocup import policy, engine, apply, options, roots, state, replay
from compare import check, interval
from collections import defaultdict
import numpy as np
import gzip


def repeat(budget, size, file):
    active = {
        (i, k, s): (replay(8, bytes.fromhex(r))[0], bytes.fromhex(r))
        for i, r in enumerate(roots()[:size])
        for k in (1, 2)
        for s in (0, 1)
    }
    rows = []
    for t in range(96):
        if not active:
            break
        side = (-1) ** t
        selected = {}
        req = {}
        queries = defaultdict(list)
        for key, (b, path) in active.items():
            i, k, seat = key
            if not options(b, side):
                if not options(b, -side):
                    z = check(path.hex(), seat, None)
                    rows.append(f"{i} {k} {seat} {z} {path.hex()}\n")
                else:
                    selected[key] = 64
            elif t % 2 == seat:
                queries[k].append(key)
            else:
                req[key] = (*state(b, side), 700000 + 2 * i + seat, t, budget, 0, 64, 0)
        for k, keys in queries.items():
            moves, _ = policy([state(active[key][0], side) for key in keys], k)
            selected.update(zip(keys, map(int, moves), strict=True))
        selected.update(zip(req, [m for m, n, c in engine(req.values())], strict=True))
        nxt = {}
        for key, a in selected.items():
            b, path = active[key]
            if a < 64:
                apply(b, side, a)
            nxt[key] = (b, path + bytes([a]))
        active = nxt
    assert len(rows) == 4 * size
    write(file, gzip.compress("".join(sorted(rows)).encode(), mtime=0))


def compare(budget, size):
    file = f"replicas-{budget}.gz"
    if not (out / file).exists():
        repeat(budget, size, file)
    v = np.full((4, size, 2), -1.0)
    for row in gzip.open(out / "ot-core.gz", "rt"):
        a, b, i, s, z, *_ = row.split()
        if b == str(budget) and a in ("0", "4"):
            v[0 if a == "0" else 3, int(i), int(s)] = int(z) / 2
    for row in gzip.open(out / file, "rt"):
        i, k, s, z, path = row.split()
        assert check(path, int(s), None) == int(z)
        assert path.startswith(roots()[int(i)])
        v[int(k), int(i), int(s)] = int(z) / 2
    assert np.all(v >= 0)
    x = v.mean(2)
    table(
        f"replicas-{budget}.csv",
        "fit score low high",
        [
            [a, *interval(y.tolist())]
            for a, y in zip(
                ["0", "1", "2", "vote", "mean", "vote-minus-mean"],
                [*x, x[:3].mean(0), x[3] - x[:3].mean(0)],
            )
        ],
    )


if __name__ == "__main__":
    compare(100, 96)
    compare(300, 64)
