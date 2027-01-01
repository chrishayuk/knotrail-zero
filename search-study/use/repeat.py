"""Additional paired qualification, with stronger controls and opponent."""

import numpy as np
import gzip
import subprocess
import sys
from base import lab, store, table, out
from match import openings
from compare import interval, check

starts = openings(True)
rows = []
for sims, n in [(30, 192), (100, 96)]:
    raw = "".join(f"{j} {s}\n" for j, s in list(starts.items())[:n]).encode()
    store(f"repeat{sims}.txt", raw)
    results = np.full((3, 6, n, 2), -1)
    for k in range(3):
        file = f"repeat{sims}-{k}.gz"
        if not (out / file).exists():
            assert "run" in sys.argv
            text = subprocess.check_output(
                [lab / "port/play", "play", str(k), str(sims)], input=raw
            )
            store(file, gzip.compress(text, mtime=0))
        for row in gzip.decompress((out / file).read_bytes()).decode().splitlines():
            tag, j, a, s, z, path = row.split(",")
            j, a, s, z = map(int, [j, a, s, z])
            assert (
                tag == "game"
                and path.startswith(starts[j])
                and check(path, s, None) == z
            )
            idx = k, a, j - 8000, s
            assert results[idx] == -1
            results[idx] = z
        print(sims, k, "verified", flush=True)
    assert results.min() >= 0
    pts = results.sum(3) * 25
    for a, name in enumerate(
        ["ordinary", "selected", "edge", "one", "edge_plus_one", "old_full"]
    ):
        x = pts[:, a]
        rows.append(
            [
                sims,
                name,
                *interval(x.mean(0).tolist()),
                *interval((pts[:, 1] - x).mean(0).tolist()),
                *x.mean(1),
            ]
        )
        print(rows[-1], flush=True)
table("repeat.csv", "sims arm score lo hi selected_minus_arm d_lo d_hi h1 h2 h3", rows)
