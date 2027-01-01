"""Secondary UCT 100 test including the intention forecast."""

import gzip
import sys
import numpy as np
from common import out, table, read, store
from tournament import games, generate
from compare import check, interval


def main():
    starts = generate(True)
    arms = [0, 1, 4, 6]
    results = np.full((3, 4, 96, 2), -1)
    counts = np.zeros((4, 6), int)
    for k in range(3):
        file = f"strong-{k}.gz"
        if not (out / file).exists():
            assert "run" in sys.argv
            store(file, gzip.compress(games(k, starts, True), mtime=0))
        for row in read(out / file):
            j, a, s, z, path, *meta = row.split()
            j, a, s, z = map(int, (j, a, s, z))
            ix = k, arms.index(a), j, s
            assert (
                results[ix] == -1
                and path.startswith(starts[j])
                and check(path, s, None) == z
            )
            results[ix] = z
            counts[ix[1]] += np.array(meta, int)
        print(k, "verified", flush=True)
    assert results.min() >= 0
    scores = results.sum(3) * 25
    rows = []
    for i, label in enumerate(["parent", "board", "gated", "plan"]):
        v = scores[:, i]
        rows.append(
            [
                label,
                *interval(v.mean(0).tolist()),
                *interval((v - scores[:, 1]).mean(0).tolist()),
                *v.mean(1),
                *counts[i],
            ]
        )
    table(
        "strong.csv",
        "arm score lo hi vs_board d_lo d_hi h1 h2 h3 choices used changed_vs_board long persistent abandoned",
        rows,
    )


if __name__ == "__main__":
    main()
