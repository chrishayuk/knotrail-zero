"""Reserve Direct openings without any model prediction or value label."""

from pathlib import Path
import random
import runpy

prior = runpy.run_path("scripts/structure-starts.py")
used = prior["used"].copy()
rng = random.Random(303024)
openings = []
for _ in range(500000):
    s = "".join(str(rng.randrange(7)) for _ in range(6))
    k = prior["key"](s)
    if k not in used:
        openings.append(s)
        used.add(k)
        if len(openings) == 512:
            break
assert len(openings) == 512
out = Path("results/objectives/openings.txt")
data = "\n".join(openings) + "\n"
if out.exists():
    assert out.read_text() == data
else:
    out.write_text(data)
