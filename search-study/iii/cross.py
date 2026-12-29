"""Post-hoc factorial split of Othello cohort and opening effects."""

import subprocess
import gzip
import csv
import sys
import numpy as np
from reversi_audit import root, check, interval, save

previous = {}
panels = {}
for depth, rows in [
    (8, gzip.open(root / "ties.csv.gz", "rt")),
    (16, (root / "s1024/confirmation.csv").open()),
]:
    with rows:
        if depth == 16:
            next(rows)
        for r in csv.reader(rows):
            k, seat, opp, i, z = map(int, r[:5])
            if opp != 30:
                continue
            if depth == 8:
                if i in range(1, 7):
                    continue
                if i:
                    i -= 6
            elif i:
                i += 3
            s = r[5]
            assert panels.setdefault((depth, k), s[: 2 * depth]) == s[: 2 * depth]
            previous[depth, k, seat, i] = (z, s)
dest = root / "cross.csv.gz"
if "run" in sys.argv:
    raw = subprocess.check_output(
        ["work/iii/port/play", "cross"],
        input="".join(f"{k} {seq}\n" for (_, k), seq in panels.items()).encode(),
    )
    if dest.exists():
        assert gzip.decompress(dest.read_bytes()) == raw
    else:
        dest.write_bytes(gzip.compress(raw, mtime=0))
points = {n: np.full((7, 256, 2), -1) for n in [8, 16]}
with gzip.open(dest, "rt") as f:
    for row in csv.reader(f):
        n, k, seat, i, z = map(int, row[:5])
        line = row[-1]
        assert points[n][i, k, seat] == -1 and check(line, seat, None) == z
        assert line.startswith(panels[n, k])
        assert previous.pop((n, k, seat, i), (z, line)) == (z, line)
        points[n][i, k, seat] = z
assert not previous
summary = []
for depth, values in points.items():
    assert np.min(values) >= 0
    rates = 25 * values.sum(axis=2)
    a, b = rates[1:4].mean(axis=0), rates[4:].mean(axis=0)
    for label, x in zip(
        [
            "empty",
            421021,
            421022,
            421023,
            421081,
            421082,
            421083,
            "first",
            "replication",
            "first_minus_replication",
        ],
        [*rates, a, b, a - b],
        strict=True,
    ):
        summary.append([depth, label, *interval(x.tolist())])
save("cross.csv", "depth policy score lo hi", summary)
