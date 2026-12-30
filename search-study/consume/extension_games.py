"""Paired remeasurement after transitioning from a stored to a learned library."""

from catalog import check as freeze, layout, setup
from matches import replay, state, check
from larger import starts, labels
from shared_v import res, interval, store, table
from fast import call
import gzip
import sys
import numpy as np


def matches(k):
    p = starts()[:512]
    scores = []
    paths = []
    setup(k)
    for block in range(16):
        file = f"library-{k}-{block}.gz"
        if not (res / file).exists():
            assert "play" in sys.argv
            q = [
                (*state(replay(8, p[i])[0], 1), s, 790200 + i * 2 + s, 100)
                for i in range(32 * block, 32 * block + 32)
                for s in (0, 1)
            ]
            lines = call(k, "match", q, "library")
            store(file, gzip.compress(("\n".join(lines) + "\n").encode(), mtime=0))
        for j, (source, line) in enumerate(
            zip(
                gzip.open(res / f"later-{k}-{block}.gz", "rt"),
                gzip.open(res / file, "rt"),
                strict=True,
            )
        ):
            i = 32 * block + j // 2
            old = source.split()
            seq = line.split()
            assert seq[-4:] == [
                old[labels.index(n)]
                for n in ("review", "repeat", "witness", "ordinary")
            ]
            values = {g: check(p[i].hex() + g, j % 2, None) / 2 for g in set(seq)}
            scores.append([values[g] for g in seq])
            paths.append(seq)
        print("library", k, block, flush=True)
    return np.array(scores).reshape(512, 2, -1), np.array(paths).reshape(512, 2, -1)


def report():
    freeze()
    names = [name for _, name in layout]
    data, paths = zip(*(matches(k) for k in range(3)))
    out = []
    for tag, sl in [
        ("all", slice(None)),
        ("random", slice(256)),
        ("uct", slice(256, None)),
    ]:
        v = np.stack(data)[:, sl]
        # Object strings keep the original archive paths comparable across batches.
        p = np.stack(paths)[:, sl]
        for j, arm in enumerate(names):
            for r, ref in enumerate(names):
                d = (v[:, :, :, j] - v[:, :, :, r]).mean((0, 2))
                out.append(
                    [
                        tag,
                        arm,
                        ref,
                        len(d),
                        int((p[:, :, :, j] != p[:, :, :, r]).sum()),
                        *v[:, :, :, j].mean((1, 2)),
                        *interval(v[:, :, :, j].mean((0, 2))),
                        *interval(d),
                    ]
                )
    table(
        "library.csv",
        "family arm ref openings changed h0 h1 h2 score low high delta lower upper",
        out,
    )


if __name__ == "__main__":
    report()
