"""Post-selection replication. No fitting or configuration changes."""

from journal import out, lines, save, table
from rounds import generate, panel
from compare import check, interval
import numpy as np
import gzip
import sys


def main():
    paths = generate(True)
    starts = dict(enumerate(paths, 1000))
    scores = np.full((3, 2, 512, 2), -1.0)
    for k in range(3):
        for h in range(4):
            name = f"repeat-{k}-{h}.gz"
            if not (out / name).exists():
                assert "run" in sys.argv
                batch = {j: p for j, p in starts.items() if (j - 1000) // 128 == h}
                save(name, gzip.compress(panel(k, batch, (1, 2)), mtime=0))
            for row in lines(name):
                *ids, path = row.split()
                j, a, s, z = map(int, ids)
                idx = (k, a - 1, j - 1000, s)
                assert (
                    scores[idx] < 0
                    and path.startswith(starts[j])
                    and check(path, s, None) == z
                )
                scores[idx] = z / 2
            print(k, h, flush=True)
    assert scores.min() >= 0
    report = []
    for family, span in [
        ("all", slice(None)),
        ("uniform", slice(256)),
        ("uct", slice(256, None)),
    ]:
        v = scores[:, :, span].mean(3)
        d = v[:, 1] - v[:, 0]
        report.append(
            [family, *v.mean((0, 2)), *d.mean(1), *interval(d.mean(0).tolist())]
        )
    table(
        "replication.csv",
        "family additive interactive delta0 delta1 delta2 diff lo hi",
        report,
    )


if __name__ == "__main__":
    main()
