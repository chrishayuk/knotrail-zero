"""Post-hoc private term deletions. Never used during training or policy selection."""

import csv
import gzip
import numpy as np
import random
import subprocess
import sys
from pathlib import Path
from reversi_audit import check, save, interval, root

seeds = [421021, 421022, 421023, 421081, 421082, 421083]
starts = {}
control = {}
with gzip.open(root / "cross.csv.gz", "rt") as f:
    for row in csv.reader(f):
        depth, pair, seat, i, z = map(int, row[:5])
        if depth != 16 or pair >= 128 or i == 0:
            continue
        starts[pair] = row[-1][:32]
        control[pair, seat, i - 1] = row[-1]
assert len(starts) == 128 and len(control) == 1536
spec = []
support = []
for seed in seeds:
    text = (root / f"s1024/{seed}.policy").read_text()
    group = set()
    full = set()
    for j, line in enumerate(text.splitlines()):
        full.add(j)
        possible = set(range(64))
        for pred in line.split()[3:]:
            dy, dx, mask = map(int, pred.split(","))
            possible = {
                x
                for x in possible
                if mask & (7 if 0 <= x // 8 + dy < 8 and 0 <= x % 8 + dx < 8 else 8)
            }
        if possible and possible <= {0, 7, 56, 63}:
            group.add(j)
    randomizer = random.Random(421087 + seed)
    arms = [full, full - group, group]
    arms.extend(
        full - set(randomizer.sample(sorted(full), len(group))) for _ in range(16)
    )
    support.append(
        [seed, len(full), len(group), " ".join(str(i + 1) for i in sorted(group))]
    )
    for ids in arms:
        spec.append(" ".join(map(str, [seed, *sorted(ids)])))
save("block.csv", "seed total confined one_based_lines", support)
dest = root / "removal.csv.gz"
if "run" in sys.argv:
    Path("work/iii/remove.txt").write_text("\n".join(spec) + "\n")
    data = subprocess.check_output(
        ["work/iii/port/play", "remove"],
        input="".join(f"{k} {starts[k]}\n" for k in range(128)).encode(),
    )
    if dest.exists():
        assert gzip.decompress(dest.read_bytes()) == data
    else:
        dest.write_bytes(gzip.compress(data, mtime=0))
scores = np.full((6, 19, 128, 2), -1)
with gzip.open(dest, "rt") as f:
    cache = {}
    for row in csv.reader(f):
        n, pair, seat, i, pts = map(int, row[:5])
        k, arm = divmod(i, 19)
        assert scores[k, arm, pair, seat] == -1
        line = row[-1]
        assert n == 16 and line.startswith(starts[pair])
        if not arm:
            assert control.pop((pair, seat, k)) == line
        if (seat, line) not in cache:
            cache[seat, line] = check(line, seat, None)
        assert cache[seat, line] == pts
        scores[k, arm, pair, seat] = pts
assert not control and np.min(scores) >= 0
rows = []
m = 25 * scores.sum(axis=-1)
for name, values in zip([*seeds, "mean"], [*m, m.mean(axis=0)], strict=True):
    a, b, c = values[:3]
    d = values[3:].mean(axis=0)
    rows.append(
        [
            name,
            *[round(float(v.mean()), 4) for v in [a, b, c, d]],
            *interval((a - b).tolist()),
            *interval((d - b).tolist()),
        ]
    )
save(
    "removal.csv",
    "seed intact without only random_removal loss lo hi excess lo_extra hi_extra",
    rows,
)

sensitivity = []
for name, ids in [("first", [0, 1, 2]), ("replication", [3, 4, 5])] + [
    (f"omit{seed}", [j for j in range(6) if j != i]) for i, seed in enumerate(seeds)
]:
    vals = m[ids].mean(axis=0)
    sensitivity.append(
        [
            name,
            *interval((vals[0] - vals[1]).tolist()),
            *interval((vals[3:].mean(axis=0) - vals[1]).tolist()),
        ]
    )
save("sensitivity.csv", "cohort loss lo hi excess lo_extra hi_extra", sensitivity)
