"""Conditional audit on existing games. All annotations are post-fit."""

from pathlib import Path
import numpy as np
from reversi_audit import save


def audit(source, first, offset):
    obs = np.loadtxt(Path("work/iii") / source, dtype=np.uint64)
    game, ply, mine, theirs, action, top, flipped, replies, passed = obs.T
    assert np.array_equal(np.unique(game), np.arange(256))
    start = np.r_[
        0, np.flatnonzero((game[1:] != game[:-1]) | (ply[1:] != ply[:-1])) + 1
    ]
    size = np.diff(np.r_[start, len(action)])
    assert size.min() >= 2
    idx = np.repeat(np.arange(len(start)), size)
    assert np.array_equal(mine[start][idx], mine)
    assert np.array_equal(theirs[start][idx], theirs)
    game_id = game[start].astype(int)
    x, y = action.astype(int) % 8, action.astype(int) // 8
    a, b = np.sort([np.minimum(x, 7 - x), np.minimum(y, 7 - y)], axis=0)
    near = np.zeros(len(x), bool)
    for p in [0, 7, 56, 63]:
        vacant = ((mine | theirs) & np.uint64(1 << p)) == 0
        near |= vacant & (np.maximum(abs(x - p % 8), abs(y - p // 8)) == 1)
    site = (4 * a + b) * 2 + near
    assert flipped.max() < 64
    key = idx * 32 + site
    for name, group in [
        ("all", idx),
        ("site", key),
        ("site_flips", key * 64 + flipped.astype(int)),
    ]:
        _, slot, counts = np.unique(group, return_inverse=True, return_counts=True)
        for j in [-1, 0, 1, 2]:
            best = (
                ((top >> (offset + j)) & 1).astype(float)
                if j >= 0
                else np.ones(len(top))
            )
            n = np.add.reduceat(best, start)
            assert np.all(n >= 1)
            wt = best / n[idx]
            coverage = np.add.reduceat(wt * (counts[slot] > 1), start)
            for metric, raw in [("replies", replies), ("pass", passed)]:
                matched = np.bincount(slot, weights=raw.astype(float)) / counts
                delta = np.add.reduceat((raw.astype(float) - matched[slot]) * wt, start)
                if j < 0:
                    assert np.max(np.abs(delta)) < 1e-10
                    continue
                for segment, take in [
                    ("all", size > 0),
                    ("early", ply[start] < 20),
                    ("middle", (ply[start] >= 20) & (ply[start] < 40)),
                    ("late", ply[start] >= 40),
                ]:
                    d = delta[take]
                    g = np.bincount(game_id[take], weights=d - d.mean(), minlength=256)
                    radius = 1.96 * np.linalg.norm(g) / len(d) * (256 / 255) ** 0.5
                    yield [
                        first + j,
                        name,
                        metric,
                        segment,
                        len(d),
                        *[
                            round(float(v), 7)
                            for v in [
                                coverage[take].mean(),
                                d.mean(),
                                d.mean() - radius,
                                d.mean() + radius,
                            ]
                        ],
                    ]


save(
    "matched.csv",
    "seed match metric phase decisions support delta lo hi",
    [*audit("othello.obs", 421021, 7), *audit("confirm.obs", 421081, 1)],
)
