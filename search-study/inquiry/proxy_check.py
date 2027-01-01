"""Exploratory diagnostic. Could a replica of the training target resolve this pair?"""

from evidence import table
from queries import Address, from_batch, choose, names
from inspect_inquiry import sample
from rollouts import run, parse
import numpy as np
import sys

if __name__ == "__main__":
    boards = list(sample())
    if "run" in sys.argv:
        run(boards)
    v = list(parse("visits.gz"))
    y = list(parse("outcomes.gz"))
    assert len(y) == len(boards) and len(v) == len(y) * 4
    assert all(
        set(m) == set(y[i % len(y)]) and sum(m.values()) == 511 for i, m in enumerate(v)
    )
    rows = []
    phases = []
    empty = np.array([64 - (x | y).bit_count() for x, y in boards])
    for k in range(3):
        q = from_batch(Address(k, boards))
        pred = choose(q, "othello", k)
        a, c = q.moves.T
        exact = np.array([z[j] - z[i] for z, i, j in zip(y, a, c, strict=True)])
        d = np.array(
            [m[c[i % len(c)]] - m[a[i % len(a)]] for i, m in enumerate(v)]
        ).reshape(4, -1)
        prefer = d[0] > 0
        for label, swap in [
            ("single", prefer),
            ("unanimous", (d > 0).all(0)),
            ("sum", d.sum(0) > 0),
            *zip(names, pred),
        ]:
            for stage, mask in [("5-8", empty >= 5), ("2-4", empty < 5)]:
                applied = swap & mask
                suc = (exact > 0) & mask
                err = (exact < 0) & mask
                phases.append(
                    [
                        k,
                        stage,
                        label,
                        mask.sum(),
                        suc.sum(),
                        err.sum(),
                        applied.sum(),
                        (applied & suc).sum(),
                        (applied & err).sum(),
                        (applied & (d > 0).all(0)).sum(),
                        (applied & (d < 0).all(0)).sum(),
                    ]
                )
            rows.append(
                [
                    k,
                    label,
                    len(y),
                    swap.sum(),
                    sum(swap & (exact > 0)),
                    sum(swap & (exact < 0)),
                    sum(swap & prefer),
                    sum(swap & (d[0] < 0)),
                    sum(swap & (d > 0).all(0)),
                    sum(swap & (d < 0).all(0)),
                ]
            )
    table(
        "proxy.csv",
        "history arm n swaps better worse single_support single_oppose all_support all_oppose",
        rows,
    )
    table(
        "stages.csv",
        "history stage arm n available risk swaps better worse all_support all_oppose",
        phases,
    )
