"""Verify all completed records independently and aggregate by opening pair."""

from shared import out, table
from compare import check
from collections import defaultdict
import numpy as np
import gzip
import math
import sys

names = "Direct Guided Value Champion Consolidated".split()
games = defaultdict(dict)
meters = defaultdict(lambda: [[], []])


def add(key, i, seat, z, ticks):
    g = games[key]
    assert (i, seat) not in g and z in (0, 1, 2)
    g[i, seat] = z / 2
    for t, tick in enumerate(ticks):
        count, us = map(float, tick.split("/"))
        if count or us:
            meters[key][(seat + t) % 2].append((count, us))


def interval(x, scale=1):
    # Conservative finite-sample bound for tiny panels. For >=24 pairs
    # report an approximate normal interval, with openings as clusters.
    avg = np.mean(x)
    n = len(x)
    err = (
        1.96 * np.std(x, ddof=1) / math.sqrt(n)
        if n >= 24 and np.ptp(x) > 0
        else scale * math.sqrt(math.log(40) / (2 * n))
    )
    return [
        round(100 * a, 3) for a in [avg, max(1 - scale, avg - err), min(1, avg + err)]
    ]


def othello():
    starts = (out / "ot-starts.txt").read_text().splitlines()
    for file in sorted(out.glob("ot-*.gz")):
        kind = file.stem[3:]
        for line in gzip.open(file, "rt"):
            a, b, i, seat, z, path, *ticks = line.split()
            seat, z, i = map(int, [seat, z, i])
            root = "" if kind == "standard" else starts[i]
            assert path.startswith(root) and len(ticks) * 2 + len(root) == len(path)
            assert check(path, seat, None) == z
            for j, t in enumerate(ticks):
                count = float(t.split("/")[0])
                if kind == "clock":
                    continue
                if int(path[len(root) + 2 * j :][:2], 16) == 64:
                    assert not count
                elif (j + seat) % 2:
                    assert count == (int(b) if b.isdigit() else 0)
                else:
                    assert count == (0 if a in ("0", "4") else 100)
            add(("ot", kind, names[int(a)], b), i, seat, z, ticks)


def connect():
    sys.path.insert(0, "neural")
    from player import position, play, legal, result
    from external import measure, cases

    starts = (out / "roots.txt").read_text().splitlines()
    for file in [out / "fixed.gz", *sorted(out.glob("clock-*.txt"))]:
        if not file.exists():
            continue
        lines = (
            gzip.open(file, "rt")
            if file.suffix == ".gz"
            else file.read_text().splitlines()
        )
        for line in lines:
            a, b, n, m, clock, i, seat, z, path, *ticks = line.split()
            seat, z, i = map(int, [seat, z, i])
            assert path.startswith(starts[i]) and len(path) == 6 + len(ticks)
            s = position(path[:6])
            for j, (mv, tick) in enumerate(zip(map(int, path[6:]), ticks, strict=True)):
                assert result(s) is None and mv in legal(s)
                s = play(s, mv)
                count = int(tick.split("/")[0])
                assert count > 0 if int(clock) else count == int((n, m)[(j + seat) % 2])
            assert z == 1 + result(s) * (-1) ** ((len(ticks) + seat) % 2)
            add(
                ("c4", clock + "ms" if clock != "0" else n + "v" + m, a, b),
                i,
                seat,
                z,
                ticks,
            )
    rows = cases()
    hit = {}
    for path in sorted(out.glob("exam-*.txt")):
        moves = list(map(int, path.read_text().strip()))
        h = np.array([measure([a], [r]) for a, r in zip(moves, rows, strict=True)])
        hit[path.stem[5:]] = h
    report = []
    for label, h in hit.items():
        ref = hit["8-" + label.split("-")[1]]
        report.append(
            [
                label,
                len(h),
                sum(h),
                round(h.mean() * 100, 3),
                sum(h > ref),
                sum(h < ref),
            ]
        )
    table("connect-exam.csv", "arm n optimal percent repaired spoiled", report)


def elo():
    # Fit penalised Bradley-Terry to actual W/D/L half-points.
    group = {
        k: v
        for k, v in games.items()
        if k[0] == "ot" and k[1] in ("core", "deep", "external")
    }
    labels = sorted({p for k in group for p in k[2:]} - {"100"})

    def ix(p):
        return np.array([float(p == x) for x in labels])

    x = np.array([ix(k[2]) - ix(k[3]) for k in group])
    n = np.array([len(g) for g in group.values()])
    y = np.array([sum(g.values()) for g in group.values()])
    scale = 400 / np.log(10)
    w = np.zeros(len(labels))
    ridge = (scale / 400) ** 2
    for _ in range(25):
        p = 1 / (1 + np.exp(-x @ w))
        h = x.T @ ((n * p * (1 - p))[:, None] * x) + ridge * np.eye(len(w))
        w += np.linalg.solve(h, x.T @ (y - n * p) - ridge * w)
    table(
        "ot-elo.csv",
        "player relative_elo",
        sorted(
            [("100", 0)] + [(p, round(s * scale, 1)) for p, s in zip(labels, w)],
            key=lambda r: -r[1],
        ),
    )


def summarize():
    stats = []
    contrasts = []
    for k, g in sorted(games.items()):
        assert set(g) == {(j, s) for j in range(len(g) // 2) for s in [0, 1]}

        def scores(d):
            return np.array([(d[i, 0] + d[i, 1]) / 2 for i in range(len(d) // 2)])

        x = scores(g)
        wdl = [list(g.values()).count(x) for x in [1.0, 0.5, 0.0]]
        costs = [
            round(v, 2)
            for side in meters[k]
            for v in (np.mean(side, axis=0) if side else (0, 0))
        ]
        stats.append([*k, len(g), *wdl, *interval(x), *costs])
        for ref in ["8", "7", "uct"] if k[0] == "c4" else ["Direct", "Guided", "Value"]:
            key = (*k[:2], ref, k[3])
            if key in games and key != k and set(games[key]) == set(g):
                contrasts.append(
                    [*k, ref, len(x), *interval(x - scores(games[key]), 2)]
                )
    table(
        "standings.csv",
        "game format entrant opponent games wins draws losses pct low high sims_a us_a sims_b us_b",
        stats,
    )
    table(
        "contrasts.csv",
        "game format entrant opponent reference pairs pp low high",
        contrasts,
    )


if __name__ == "__main__":
    for name in [
        "ot-core.gz",
        "ot-external.gz",
        "ot-standard.gz",
        "ot-clock.gz",
        "ot-deep.gz",
        "fixed.gz",
        "clock-25.txt",
        "clock-100.txt",
        "clock-1000.txt",
    ]:
        assert (out / name).exists(), name
    othello()
    connect()
    elo()
    summarize()
    print(sum(len(g) for g in games.values()), "replayed")
