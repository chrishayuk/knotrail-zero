"""Private retrospective occlusion. No masked policy or labels are exported for play."""

import json
import numpy as np
from common import out, use, read, table
from games import replay
from portable import parent, codes
from convert import observe, apply, choices
from transfer import coords, bit
from diagnose import states
from collections import Counter


def remove(b, ms, z, mute):
    idx, masks, w = parent(1, 8)
    board = np.array([1 if i not in b else 2 + (b[i] == -1) for i in range(64)] + [0])
    contributions = (codes[board[idx[ms]]] & masks).all(axis=2) * w
    return z - contributions[:, list(mute)].sum(1)


def leader(b, mute):
    ms, z = observe(1, b, 1)
    v = remove(b, ms, z[:, 0], mute)
    return [int(a) for a in ms[v == max(v)]]


def prove(b, s, mute):
    ops = choices(b, s)
    if not ops:
        if not choices(b, -s):
            return sum(b.values())
        return prove(b, -s, mute)
    if s == 1:
        ops = leader(b, mute)
    return min(prove(apply(b, s, a), -s, mute) for a in ops)


def main():
    e = json.loads((use / "results/swings.json").read_text())["better"]
    b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(e["prefix"])])
    b = {p: c * s for p, c in b.items()}
    next_b = apply(apply(b, 1, 48), -1, 49)
    tests = [(), (22,), (23,), (22, 23)]
    summary = []
    for mute in tests:
        summary.append(
            [
                "+".join(map(str, mute)) or "none",
                " ".join(coords(bit(leader(b, mute)), 8)),
                " ".join(coords(bit(leader(next_b, mute)), 8)),
                prove(b, 1, mute),
            ]
        )
    panel = []
    for name in ["games", "repeat30"]:
        for line in read(use / f"results/{name}-1.gz"):
            if line.startswith("game,"):
                _, j, arm, seat, z, path = line.split(",")
                if arm == "1":
                    panel.append(states(path, int(seat))[0])
    boards = sorted({(x, y) for r in panel for t, us, x, y, ms, a in r if len(ms) > 1})
    labels = {}
    for key, line in zip(boards, read(out / "wdl-1.gz"), strict=True):
        packed = list(map(int, line.split()))
        labels[key] = dict(zip(packed[::2], packed[1::2]))
    counts = [Counter() for _ in tests]
    for r in panel:
        for t, us, x, y, ms, a in r:
            if not us or len(ms) < 2:
                continue
            board = {p: 1 if x >> p & 1 else -1 for p in range(64) if (x | y) >> p & 1}
            ops, z = observe(1, board, 1)
            v = labels[x, y]
            assert ms == ops.tolist() and a in ops[z[:, 0] == z[:, 0].max()]
            for mute, c in zip(tests, counts):
                w = remove(board, ops, z[:, 0], mute)
                top = ops[w == w.max()]
                score = np.mean([v[p] for p in top])
                c.update(
                    total=1,
                    changed=int(a not in top),
                    better=int(score > v[a]),
                    worse=int(score < v[a]),
                )
    table(
        "occlusion.csv",
        "muted opening after_A7_B7 worst_disc_margin positions displaced improved hurt",
        [
            row + [c[q] for q in ["total", "changed", "better", "worse"]]
            for row, c in zip(summary, counts)
        ],
    )


if __name__ == "__main__":
    main()
