"""Scoring from frozen observations only. No rollout or outcome imports."""

from record import out
from queries import Address, pairs, from_batch
from judge import model, payload
import numpy as np
import json

arms = ["invent", "atomic", "random", "pair"]


def inputs(k, boards):
    b = Address(k, boards)
    q = from_batch(b)
    cfg = model("six", k)
    margin = payload(q, cfg, 0) - cfg["packs"][0]["cut"]
    ab = pairs(b)
    assert (b.sizes >= 2).all() and max(b.sizes) <= 6
    rank = np.empty(len(b.moves), int)
    for sl in b.slices():
        rank[sl] = np.argsort(np.argsort(-b.base[sl], kind="stable"))
    row = b.group
    col = np.arange(len(row)) - b.starts[row]
    champ = ab[np.arange(len(boards)), (margin > 0).astype(int)]
    lead = np.arange(len(row)) == champ[row]
    flags = (b.field[row] >> b.moves[:, None].astype(np.uint64) & 1).astype(bool)
    flags = np.column_stack(
        [
            flags,
            b.z == np.maximum.reduceat(b.z, b.starts, axis=0)[row],
            rank == 0,
            rank == 1,
            lead,
        ]
    )

    def pad(x, fill):
        a = np.full((len(boards), 6, *x.shape[1:]), fill, dtype=x.dtype)
        a[row, col] = x
        return a

    x = np.column_stack(
        (b.z, b.base, lead, rank == 0, rank == 1, lead * abs(margin[row]))
    )
    return dict(
        m=pad(b.moves, -1), rank=pad(rank, 10), x=pad(x, 0), f=pad(flags, False)
    )


def score(b, program=None, drop=False):
    legal = b["m"] >= 0
    x = b["x"]
    if not program:
        # Preserve the original move exactly. Only the uncertainty ordering uses the margin.
        pred = np.where(
            x[:, :, 7] > 0, 1 + x[:, :, 10], np.where(b["rank"] < 2, 1.0, 0.0)
        )
        pred += 1e-12 * x[:, :, 7]
    else:
        pred = x @ np.array(program["head"]) + program["extra"] * x[:, :, 7]
        if program["pair"]:
            legal = legal & (b["rank"] < 2)
        f = b["f"]
        for i, j, inv, w in program["terms"]:
            v = f[:, :, i]
            if j >= 0:
                if drop:
                    continue
                v = v & (f[:, :, j] ^ inv)
            pred += v * w
    return np.where(legal, pred, -np.inf)


def choose(b, program=None, drop=False):
    z = score(b, program, drop)
    high = np.partition(z, -2, axis=1)[:, -2:]
    return z.argmax(1), high[:, 1] - high[:, 0]


def checkpoints(k, arm):
    return [None] + json.loads((out / f"{arm}-{k}.json").read_text())
