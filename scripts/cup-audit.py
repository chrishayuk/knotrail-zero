"""Verify local transcripts with a grid referee and calculate predeclared pair intervals."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import combinations
import math
from pathlib import Path
from statistics import mean, median, stdev

ROOT = Path("results/clock-cup")
SIZES = {25: 256, 100: 512, 250: 512, 500: 512, 1000: 512}


def winner(s):
    """Colour that won (0 starts) or None for a full-board draw."""
    assert 7 <= len(s) <= 42
    b = {}
    height = [0] * 7
    for i, x in enumerate(map(int, s)):
        assert 0 <= x < 7 and height[x] < 6
        y = height[x]
        b[x, y] = i % 2
        height[x] += 1
        for dx, dy in [(0, 1), (1, 0), (1, -1), (1, 1)]:
            run = 1
            for step in [-1, 1]:
                j = step
                while b.get((x + j * dx, y + j * dy)) == i % 2:
                    run += 1
                    j += step
            if run >= 4:
                assert i + 1 == len(s)
                return i % 2
    assert len(s) == 42
    return None


def check_game(i, s, p, starts):
    assert s[:6] == starts[i // 2]
    w = winner(s)
    expected = 1 if w is None else 2 * int(i % 2 == w)
    assert p == expected
    return 2 - p


def direct(path, starts):
    a, n, b, m, w, d, losses, p, *games = path.read_text().split()
    assert (a, n, b, m) == ("ARENA", "0", "direct", "0")
    assert len(p) == len(games) == 2 * len(starts)
    assert [int(w), int(d), int(losses)] == [p.count(i) for i in "210"]
    return [check_game(i, s, int(p[i]), starts) for i, s in enumerate(games)]


def clock(data, ms, starts, offset=0):
    counts = [[], []]
    costs = [[], []]
    points = []
    for j, r in enumerate(data.splitlines(), offset):
        budget, index, s, z, *turns = r.split()
        assert int(budget) == ms and j == int(index)
        points.append(check_game(j, s, int(z), starts))
        assert len(turns) == len(s) - 6
        spent = [0.0, 0.0]
        for t, x in enumerate(turns):
            count, us = x.split("/")
            count = int(count)
            us = float(us)
            assert count > 0 and math.isfinite(us) and us > 0
            side = (j + t) % 2
            spent[side] += us
            # The frozen clock always finishes at or after the cumulative target.
            assert spent[side] + 0.01 * (1 + t // 2) >= 1000 * ms * (1 + t // 2)
            counts[side].append(count)
            costs[side].append(us)
    return points, counts, costs


def interval(x):
    est = mean(x)
    delta = 1.96 * stdev(x) / math.sqrt(len(x))
    return [round(v, 5) for v in (est, est - delta, est + delta)]


def score(points):
    assert len(points) % 2 == 0
    return [25 * (a + b) for a, b in zip(points[::2], points[1::2], strict=True)]


def summarize(label, points):
    pairs = score(points)
    return [
        label,
        len(points),
        *[points.count(i) for i in [2, 1, 0]],
        *interval(pairs),
        round(50 * mean(points[1::2]), 5),
        round(50 * mean(points[::2]), 5),
        *[pairs.count(i) for i in range(0, 101, 25)],
    ]


def save(dest, header, rows):
    with dest.open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def audit(folder, partial=False):
    assert __debug__
    for x in (ROOT / "protocol.sha256").read_text().splitlines():
        h, p = x.split(maxsplit=1)
        if p == "work/crossover/arena.pt" and not Path(p).exists():
            continue  # Off-machine transcript review requires no network weights.
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    starts = (ROOT / "openings.txt").read_text().splitlines()
    assert len(starts) == 512
    d = direct(folder / "games-direct.txt", starts)
    print("Direct", summarize("direct", d))
    if partial:
        verified = Counter()
        for path in folder.glob("*.pair"):
            ms, k = map(int, path.stem.split("-"))
            assert 0 <= k < SIZES[ms]
            pts, _, _ = clock(path.read_text(), ms, starts, 2 * k)
            assert len(pts) == 2
            verified[ms] += 2
        print("Timed games checked", sum(verified.values()), sorted(verified.items()))
        return
    tables = [summarize("direct", d)]
    times = []
    outcomes = {"direct": score(d)}
    for ms, n in SIZES.items():
        pts, counts, costs = clock((folder / f"games-{ms}.txt").read_text(), ms, starts)
        assert len(pts) == 2 * n
        row = summarize(ms, pts)
        tables.append(row)
        outcomes[ms] = score(pts)
        print("Guided", row)
        metrics = [ms]
        for who in [1, 0]:
            ns = counts[who]
            metrics.extend(
                [
                    len(ns),
                    round(mean(costs[who]) / 1000, 6),
                    median(ns),
                    round(mean(ns), 2),
                ]
            )
        times.append(metrics)
        print("Timing", metrics)
    assert sum(row[1] for row in tables) == 5632
    comparisons = []
    for a, b in combinations(outcomes, 2):
        x, y = outcomes[a], outcomes[b]
        delta = [j - i for i, j in zip(x, y)]
        assert len(delta) == min(len(x), len(y))
        comparisons.append([a, b, len(delta), *interval(delta)])
    save(
        folder / "scores.csv",
        "budget games wins draws losses pct low high first_pct second_pct pair_0 pair_25 pair_50 pair_75 pair_100",
        tables,
    )
    save(
        folder / "timing.csv",
        "ms guided_turns guided_ms guided_median_sims guided_mean_sims arena_turns arena_ms arena_median_sims arena_mean_sims",
        times,
    )
    save(
        folder / "changes.csv",
        "from to common_pairs difference_pp low high",
        comparisons,
    )
    save(
        folder / "paired.csv",
        "opening direct 25 100 250 500 1000",
        [
            [s, *[x[i] if i < len(x) else "" for x in outcomes.values()]]
            for i, s in enumerate(starts)
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT)
    parser.add_argument(
        "--partial",
        action="store_true",
        help="Audit saved pairs without revealing timed scores",
    )
    args = parser.parse_args()
    audit(args.folder, args.partial)
