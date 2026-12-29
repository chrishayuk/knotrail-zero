"""Make six-ply openings without evaluating positions or invoking either player."""

from pathlib import Path
import runpy
import random
from hashlib import sha256

# Existing exclusion set contains both historical starts and all reserved parents.
# Only membership is needed. The reserve's public digest must already be present.
assert Path("results/crossover/reserve.sha256").is_file()
reserve = runpy.run_path("scripts/crossover-reserve.py")
seen = reserve["used"].copy()
rng = random.Random(247020)
starts = []
while len(starts) < 512:
    s = "".join(str(rng.randrange(7)) for _ in range(6))
    k = reserve["key"](s)
    if k not in seen:
        starts.append(s)
        seen.add(k)
payload = ("\n".join(starts) + "\n").encode()
p = Path("results/clock-cup/openings.txt")
if p.exists():
    assert p.read_bytes() == payload
else:
    p.write_bytes(payload)
print(len(starts), sha256(payload).hexdigest())
