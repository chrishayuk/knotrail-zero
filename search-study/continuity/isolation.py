"""Audit-only checks for the teacher and the two 6077 decision boards."""

import json
from common import out, use, read, table
from games import replay
from transfer import bit
from compare import sym

e = json.loads((use / "results/swings.json").read_text())["better"]
prefix = [-1 if a == 64 else a for a in bytes.fromhex(e["prefix"])]
keys = set()
for path in [prefix, prefix + [48, 49], prefix + [57, 49]]:
    b, s = replay(8, path)
    keys.add(sym(*(bit(p for p in b if b[p] == c) for c in (s, -s))))
rows = []
for k in range(3):
    current = read(out / f"teach-{k}.gz")
    originals = read(use / f"results/train-{k}.gz")
    assert current != originals
    encounters = 0
    for row in current + originals:
        a, b = map(int, row.split()[2:4])
        if (a | b).bit_count() in (60, 62):
            encounters += int(sym(a, b) in keys)
    assert not encounters
    rows.append([k, len(current), len(originals), encounters])
table(
    "isolation.csv",
    "history continuity_records previous_use_records late_case_hits",
    rows,
)
