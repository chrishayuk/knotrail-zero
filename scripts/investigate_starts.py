"""Reserve 512 fresh, paired openings. No external labels or actions."""

from pathlib import Path
import random
import runpy

old = runpy.run_path("scripts/objective_starts.py")
used = old["used"].copy()
key = old["prior"]["key"]
rng = random.Random(304032)
starts = []
for _ in range(500000):
    s = "".join(str(rng.randrange(7)) for _ in range(6))
    if key(s) not in used:
        starts.append(s)
        used.add(key(s))
        if len(starts) == 512:
            break
assert len(starts) == 512
out = Path("results/investigate/openings.txt")
data = "\n".join(starts) + "\n"
if out.exists():
    assert out.read_text() == data
else:
    out.write_text(data)
