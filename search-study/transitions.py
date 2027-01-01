"""Pair decisions directly. Keep the per-board witnesses for inspecting reversals."""

import csv
import json
from pathlib import Path

base = Path("search-study/data")
boards = json.loads(Path("work/crossover/pons.json").read_text())["positions"]
moves = {m: (base / f"moves-{m}.txt").read_text().splitlines() for m in range(1, 8)}
limits = [0, 1, 10, 30, 100, 1000]


def sign(x):
    assert x != -1000
    return (x > 0) - (x < 0)


def decision(row, arm, sims):
    scores = boards[row]["scores"]
    action = int(moves[arm][row][limits.index(sims)])
    return action, sign(scores[action]), sign(max(scores))


with (
    (base / "paired.csv").open("w") as f,
    (base / "reversals.csv").open("w") as examples,
):
    out = csv.writer(f, lineterminator="\n")
    log = csv.writer(examples, lineterminator="\n")
    out.writerow("arm_a sims_a arm_b sims_b stones count repaired lost net".split())
    log.writerow(
        "row_zero_based stones direct value_direct guided_100 value_100 guided_1000 value_1000 best".split()
    )
    comparisons = [(2, 100, 2, 1000)] + [
        (2, n, m, n) for n in limits[1:] for m in [1, 3, 4, 5, 6, 7]
    ]
    for a, n, b, k in comparisons:
        stats = [[0, 0, 0] for _ in range(4)]
        for row, board in enumerate(boards):
            stones = len(board["moves"])
            x, v, best = decision(row, a, n)
            y, w, _ = decision(row, b, k)
            for idx in [0, 1 if stones <= 11 else 2 if stones <= 25 else 3]:
                counts = stats[idx]
                counts[0] += 1
                counts[1] += v < best == w
                counts[2] += w < best == v
            if (a, n, b, k) == (2, 100, 2, 1000):
                d, z, _ = decision(row, 2, 0)
                if z == best and min(v, w) < best:
                    log.writerow([row, stones, d, z, x, v, y, w, best])
        for group, (total, repaired, lost) in zip(
            ["all", "0-11", "12-25", "26-41"], stats, strict=True
        ):
            out.writerow([a, n, b, k, group, total, repaired, lost, repaired - lost])
