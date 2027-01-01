"""Match each six-empty graph decision in competition with the saved native head."""

from whole import out, variants, state, replay, bytes_to_path, gzip
from holdout import matrix, native_scores
from program import pick
from common_acq import table
import numpy as np


def audit(k):
    records = {a: [] for a in variants}
    for j in range(4):
        for line in gzip.open(out / f"cup-{j}-{k}.gz", "rt"):
            i, _, arm, opp, seat, _, path = line.split()
            if arm not in variants:
                continue
            p = bytes_to_path(bytes.fromhex(path))
            placed = 0
            for t, m in enumerate(p):
                if m < 0:
                    continue
                if placed == 54 and t % 2 == int(seat):
                    pos = state(*replay(8, p[:t]))
                    records[arm].append((int(i), opp, seat, pos, m))
                placed += 1
    boards = {r[-2] for rs in records.values() for r in rs}
    pos = {b: j for j, b in enumerate(sorted(boards))}
    b = matrix(list(pos), k)
    for a, rs in records.items():
        assert [(i, x, y, z) for i, x, y, z, _ in rs] == [
            (i, x, y, z) for i, x, y, z, _ in records[variants[0]]
        ]
        s = native_scores(k, a[6:], b)[0]
        start = b["m"][pick(b["r"], s[0])]
        end = b["m"][pick(b["r"], s[-1])]
        assert all(end[pos[p]] == m for _, _, _, p, m in rs)
        for opponent in ("uct", "edax"):
            ix = np.array([pos[p] for _, o, _, p, _ in rs if o == opponent], dtype=int)
            yield [
                k,
                a,
                opponent,
                len(ix),
                len(set(ix)),
                int((end[ix] != start[ix]).sum()),
            ]


if __name__ == "__main__":
    table(
        "cup-parity.csv",
        "fit arm opponent moves boards changed",
        [row for k in range(3) for row in audit(k)],
    )
