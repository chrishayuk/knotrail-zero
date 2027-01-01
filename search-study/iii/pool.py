"""Preserve action and CPU observations, then estimate paired block intervals."""

from pathlib import Path
from collections import defaultdict
import statistics
import sys
from spend import table, out

lab = Path("work/iii")
if "input" in sys.argv:
    roots = defaultdict(list)
    for row in (lab / "all.txt").read_text().splitlines():
        group, s = row.split()
        if group == "clock":
            roots[s[:6]].append(s)
    available = [
        k for k in (lab / "clock.txt").read_text().splitlines() if len(roots[k]) >= 4
    ]
    assert len(available) >= 512
    for k in available[:512]:
        assert len(roots[k]) >= 4
        for s in roots[k][:4]:
            print(s)
    sys.exit()
roles = ["even", "random", "unstable", "benefit"]
data = defaultdict(list)
boards = {}
for line in (out / "pool.txt").read_text().splitlines():
    b, m, us, s, prefix, a, go, n, z = line.split()
    b, m, go, n, z = map(int, (b, m, go, n, z))
    assert 0 <= m < 4 and 0 <= b < 64
    assert n >= 100 and (n == 100 or go)
    assert boards.setdefault(s, (b, prefix)) == (b, prefix)
    data[b, m].append((float(us) / 32, go, n, 50 + 100 * z / 12, s))
assert len(boards) == 2048 and len(data) == 256
summary = []
for m, name in enumerate(roles):
    groups = [data[b, m] for b in range(64)]
    for b, g in enumerate(groups):
        assert len(g) == 32 and sum(row[1] for row in g) == (32 if m == 0 else 4)
        assert [row[4] for row in g] == [row[4] for row in data[b, 0]]
    avg = [statistics.mean(row[3] for row in g) for g in groups]
    if m == 0:
        ref = avg
    delta = [v - u for u, v in zip(ref, avg, strict=True)]
    d = 1.96 * statistics.stdev(delta) / 8
    center = statistics.mean(delta)
    summary.append(
        [
            name,
            *[
                round(x, 4)
                for x in [
                    statistics.mean(g[0][0] for g in groups),
                    statistics.mean(r[2] for g in groups for r in g),
                    statistics.mean(avg),
                    center,
                    center - d,
                    center + d,
                ]
            ],
        ]
    )
table("pool.csv", "method us sims score delta lo hi", summary)
