"""Separate fit on C4 observations. The held-out outcome is agreement with UCT visits."""

from evidence import table
from queries import Questions, choose, names
from learn_questions import train
from connect import records
from learn import Model, Context
from compare import interval
from pathlib import Path
import numpy as np
import sys


def fields(cells):
    raw = [
        line.split()
        for line in Path("results/championship/direct.model").read_text().splitlines()
        if line.startswith("move-term ")
    ]
    assert len(raw) == 480
    size = max(len(t) - 3 for t in raw)
    ix = np.full((42, len(raw), size), 42, np.uint8)
    masks = np.full((len(raw), size), 15, np.uint8)
    for j, t in enumerate(raw):
        for h, code in enumerate(t[3:]):
            dy, dx, masks[j, h] = map(int, code.split(","))
            for p in range(42):
                if 0 <= p % 7 + dx < 7 and 0 <= p // 7 + dy < 6:
                    ix[p, j, h] = p + dx + 7 * dy
    w = np.array([float(t[1]) for t in raw])
    bins = []
    for a in range(0, len(cells), 48):
        f = (cells[a : a + 48, ix] & masks).all(3)
        bins.append(np.packbits(f.transpose(0, 2, 1), axis=2, bitorder="little"))
    return np.concatenate(bins), w


def data(k, fit):
    model = Model(f"c4-{k}")
    rows = []
    for g, t, m, z, f, y, a in records(k):
        if (g < 128) != fit:
            if fit:
                break
            continue
        if t == 0:
            heights = np.zeros(7, int)
            cells = np.ones(43, np.uint8)
            cells[-1] = 8
        assert heights.sum() == t and set(m) == set(np.where(heights < 6)[0])
        if len(m) > 1:
            z0 = model.decide(Context(), m, z, f)[0][1]
            u, v = np.argsort(-z0, kind="stable")[:2]
            sites = m + 7 * heights[m]
            rows.append(
                (
                    g,
                    cells.copy(),
                    sites[[u, v]],
                    z0[u] - z0[v],
                    z[u, [0, 4, 5]] >= z[v, [0, 4, 5]],
                    y[[u, v]],
                    y.max(),
                    z[[u, v], 1],
                )
            )
        cells[heights[a] * 7 + a] = 2
        heights[a] += 1
        cells = np.array([0, 1, 4, 0, 2, 0, 0, 0, 8], np.uint8)[cells]
    ids, boards, moves, gaps, heads, y, opt, expected = map(np.array, zip(*rows))
    maps, w = fields(boards)
    actual = np.column_stack(
        [
            np.sum(
                ((maps[np.arange(len(rows)), :, p // 8] >> (p % 8)[:, None]) & 1) * w,
                axis=1,
            )
            for p in moves.T
        ]
    )
    assert np.allclose(actual, expected, atol=1e-5), (actual[:5], expected[:5])
    return Questions(7, 6, moves, maps, gaps, heads), ids, y, opt


def novelty(k):
    known = set()
    for g, t, m, z, f, y, a in records(k):
        if t == 0:
            board = np.zeros((6, 7), np.uint8)
        if len(m) > 1:
            key = min(board.tobytes(), board[:, ::-1].tobytes())
            if g >= 128:
                yield key not in known
            known.add(key)
        board[np.count_nonzero(board[:, a]), a] = 1 + t % 2


if __name__ == "__main__":
    fit = sys.argv[1] == "fit"
    stats = []
    fresh = []
    for k in range(3):
        q, ids, y, opt = data(k, fit)
        if fit:
            mapped = np.select(
                [ids < 40, ids < 80, ids < 104],
                [ids, ids - 40 + 64, ids - 80 + 128],
                default=ids - 104 + 160,
            )
            train("connect", k, q, mapped, np.sign(y[:, 1] - y[:, 0]))
        else:
            assert set(ids) == set(range(128, 192))
            result = np.where(choose(q, "connect", k), y[:, 1], y[:, 0])
            keep = np.array(list(novelty(k)))
            for arm, x in zip(names, result, strict=True):
                gain = (x == opt).astype(int) - (y[:, 0] == opt)
                fresh.append(
                    [
                        k,
                        arm,
                        keep.sum(),
                        sum(x[keep] == opt[keep]),
                        *interval(
                            [
                                gain[(ids == i) & keep].mean()
                                for i in range(128, 192)
                                if any((ids == i) & keep)
                            ]
                        ),
                    ]
                )
                stats.append(
                    [
                        k,
                        arm,
                        len(ids),
                        sum(x == opt),
                        sum(x > y[:, 0]),
                        sum(x < y[:, 0]),
                        *interval([gain[ids == i].mean() for i in range(128, 192)]),
                    ]
                )
    if not fit:
        table(
            "connect.csv",
            "history arm positions agreement better worse game_delta low high",
            stats,
        )
    if not fit:
        table(
            "unseen.csv", "history arm positions agreement game_delta low high", fresh
        )
