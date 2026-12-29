"""Exchange learner seeds on two selected histories. No policy tuning."""

import csv
import gzip
import subprocess
import sys
import numpy as np
from reversi_audit import root, save, interval, check

destination = root / "refit.csv.gz"
seeds = (421023, 421082)
panel = {}
points = np.full((2, 2, 256, 2), -1)
with gzip.open(root / "cross.csv.gz", "rt") as f:
    for depth, k, seat, i, z, line in csv.reader(f):
        if depth != "16" or i not in ("3", "5"):
            continue
        k, seat = int(k), int(seat)
        j = int(i == "5")
        assert panel.setdefault(k, line[:32]) == line[:32]
        assert points[j, j, k, seat] == -1
        points[j, j, k, seat] = int(z)
assert len(panel) == 256
if "run" in sys.argv:
    raw = subprocess.check_output(
        ["work/iii/port/play", "exchange", "1024"],
        input="".join(f"{k} {panel[k]}\n" for k in range(256)).encode(),
    )
    if destination.exists():
        assert gzip.decompress(destination.read_bytes()) == raw
    else:
        destination.write_bytes(gzip.compress(raw, mtime=0))
with gzip.open(destination, "rt") as f:
    for depth, k, seat, i, z, line in csv.reader(f):
        k, seat, i, z = map(int, [k, seat, i, z])
        assert (
            depth == "16" and line.startswith(panel[k]) and check(line, seat, None) == z
        )
        assert points[i, 1 - i, k, seat] == -1
        points[i, 1 - i, k, seat] = z
assert points.min() >= 0
scores = points.sum(axis=-1) * 25
all_rows = []
for i, exp in enumerate(seeds):
    for j, learner in enumerate(seeds):
        base = root / "s1024" / (str(exp) if i == j else f"refit-{exp}")
        with base.with_suffix(".csv").open() as f:
            progress = list(csv.DictReader(f))
        last = progress[-1]
        if i != j:
            assert all(
                int(r["experience"]) == exp and int(r["learner"]) == learner
                for r in progress
            )
        assert len(base.with_suffix(".policy").read_text().splitlines()) == int(
            last["terms"]
        )
        all_rows.append(
            [
                exp,
                learner,
                last["terms"],
                last["heldout_kl"],
                *interval(scores[i, j].tolist()),
            ]
        )
save("refit.csv", "experience learner terms kl score lo hi", all_rows)
diffs = []
a, b = scores
for name, v in [
    ("original", a[0] - b[1]),
    ("swapped", a[1] - b[0]),
    ("learner_23_minus_82_data_23", a[0] - a[1]),
    ("learner_23_minus_82_data_82", b[0] - b[1]),
    ("experience_23_minus_82", a.mean(axis=0) - b.mean(axis=0)),
    ("learner_23_minus_82", scores[:, 0].mean(axis=0) - scores[:, 1].mean(axis=0)),
    ("interaction", (a[0] - a[1]) - (b[0] - b[1])),
]:
    diffs.append([name, *interval(v.tolist())])
save("refit_effects.csv", "contrast diff lo hi", diffs)
