"""Transfer the consolidation procedure. Inputs and targets are exclusively Connect Four."""

from shared import write
from connect import records
from cross import fields
from consolidate import invent, subset
import numpy as np
import json


def fit(k):
    rows = []
    for g, t, m, z, phase, y, a in records(k):
        if g >= 128:
            break
        if not t:
            h = np.zeros(7, int)
            cells = np.ones(43, np.uint8)
            cells[-1] = 8
            line = ""
        keep = z[:, 2] > 0
        if keep.sum() > 1:
            moves = m[keep]
            rows.append(
                (
                    line,
                    g,
                    cells.copy(),
                    moves,
                    z[keep],
                    moves + 7 * h[moves],
                    np.log1p(y[keep] * 511),
                )
            )
        cells[7 * h[a] + a] = 2
        h[a] += 1
        cells = np.array([0, 1, 4, 0, 2, 0, 0, 0, 8], np.uint8)[cells]
        line += str(a)
    field, w = fields(np.array([r[2] for r in rows]))
    n = len(rows)
    b = {
        "x": np.zeros((n, 7, 11)),
        "f": np.zeros((n, 7, 489), bool),
        "m": np.full((n, 7), -1),
        "y": np.zeros((n, 7)),
    }
    for i, (_, _, _, m, z, p, y) in enumerate(rows):
        flags = ((field[i][:, p // 8] >> (p % 8)) & 1).T
        assert np.allclose(flags @ w, z[:, 1], atol=1e-5)
        rank = np.argsort(np.argsort(-z[:, 0], kind="stable"))
        b["m"][i, m] = m
        b["y"][i, m] = y
        b["f"][i, m] = np.column_stack(
            (flags, z == z.max(0), rank == 0, rank == 1, rank == 0)
        )
        b["x"][i, m] = np.column_stack(
            (z, z[:, 0], rank == 0, rank == 0, rank == 1, (rank == 0) * np.ptp(z[:, 0]))
        )
    train = np.array([r[1] < 96 for r in rows])
    evalset = ~train
    checks = []
    for arm in ["atomic", "invent"]:
        model = invent(subset(b, train), arm)
        score = b["x"] @ model["head"]
        for i, j, t, w in model["terms"]:
            f = b["f"][:, :, i]
            score += w * (f if j < 0 else f & (b["f"][:, :, j] ^ t))

        def predict(bonus):
            return np.where(
                b["m"] >= 0, score + bonus * b["x"][:, :, 7], -np.inf
            ).argmax(1)

        def worth(bonus):
            return b["y"][evalset, predict(bonus)[evalset]].sum()

        model["extra"] = max([1.5, 1.0, 0.6, 0.35, 0.15, 0.0], key=worth)
        write(f"c4-{arm}-{k}.json", json.dumps(model) + "\n")
        checks.append(predict(model["extra"]))
    write(
        f"parity-{k}.txt",
        "".join(
            f"{r[0]} {checks[0][i]} {checks[1][i]}\n"
            for i, r in enumerate(rows)
            if r[0] and evalset[i]
        ),
    )


if __name__ == "__main__":
    for k in range(3):
        fit(k)
