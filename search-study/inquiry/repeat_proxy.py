"""Fresh, fixed six-empty replication. Each game contributes one board."""

from evidence import table, archive, save
from rollouts import parse, run, roots
from queries import from_batch, Address, choose, names
from fetch import raw
from compare import interval
import numpy as np
import sys
import gzip

if __name__ == "__main__":
    boards = roots()
    n = len(boards)
    if "run" in sys.argv:
        run(boards, 684200, "repeat-visits.gz")
        save(
            "repeat-values.gz",
            gzip.compress(archive.call("inspect", raw(boards)), mtime=0),
        )
    y = list(parse("repeat-values.gz"))
    v = list(parse("repeat-visits.gz"))
    assert (
        len(y) == n
        and len(v) == n * 4
        and all(
            set(z) == set(y[i % n]) and sum(z.values()) == 511 for i, z in enumerate(v)
        )
    )
    rows = []
    source = []
    for k in range(3):
        q = from_batch(Address(k, boards))
        a, c = q.moves.T
        d = np.array([z[c[i % n]] - z[a[i % n]] for i, z in enumerate(v)]).reshape(4, n)
        source.append(
            [[z[i], z[j], max(z.values())] for z, i, j in zip(y, a, c, strict=True)]
        )
        rows.append(
            np.vstack([choose(q, "othello", k), d[0] > 0, (d > 0).all(0), d.sum(0) > 0])
        )
    orig, other, opt = np.array(source).transpose(2, 0, 1)
    report = []
    for arm, change in zip(
        [*names, "single", "unanimous", "sum"],
        np.array(rows).transpose(1, 0, 2),
        strict=True,
    ):
        z = np.where(change, other, orig)
        delta = (z == opt).astype(int) - (orig == opt)
        report.append(
            [
                arm,
                z.size,
                change.sum(),
                (z > orig).sum(),
                (z < orig).sum(),
                (z == opt).sum(),
                (np.maximum(orig, other) == opt).sum(),
                *interval(delta.mean(0).tolist()),
            ]
        )
    table(
        "repeat.csv", "arm n swaps better worse optimal possible delta low high", report
    )
