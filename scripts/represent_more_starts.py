"""Disjoint openings for the separate post-championship comparison."""

import random
import runpy
from privileged_data import key, save
from represent_data import root

prior = runpy.run_path("scripts/represent_starts.py", run_name="__main__")
used = prior["used"].copy()
rng = random.Random(306014)
rows = []
for _ in range(500000):
    s = "".join(str(rng.randrange(7)) for _ in range(6))
    if key(s) not in used:
        used.add(key(s))
        rows.append(s)
        if len(rows) == 256:
            break
assert len(rows) == 256
save(root / "followup-openings.txt", "\n".join(rows) + "\n")
