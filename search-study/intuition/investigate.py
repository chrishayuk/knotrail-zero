"""Same rollout engine as ADDRESS. No exact labels or tactical tests."""

from record import save, read
import gzip
import numpy as np
import subprocess


def visits(boards, seed, file, rebuild):
    if rebuild:
        ask = "".join(
            f"{x} {y} {seed + s} {i} 512\n"
            for s in range(4)
            for i, (x, y) in enumerate(boards)
        )
        data = subprocess.check_output(
            ["work/inquiry/proxy_check", "engine", "0"], input=ask.encode()
        )
        save(file, gzip.compress(data, mtime=0))
    rows = []
    for line in read(file):
        v = list(map(int, line.split()))
        z = dict(zip(v[::2], v[1::2], strict=True))
        assert sum(z.values()) == 511
        rows.append(z)
    assert len(rows) == 4 * len(boards)
    return rows


def comparisons(moves, v):
    n = len(moves)
    a, b = moves.T
    return np.array([z[b[i % n]] - z[a[i % n]] for i, z in enumerate(v)]).reshape(4, n)
