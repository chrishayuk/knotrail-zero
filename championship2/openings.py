"""Fresh six-ply positions, sampled without evaluating any of them."""
import random
import runpy
from pathlib import Path

assert Path("results/crossover/reserve.sha256").is_file()
reserve = runpy.run_path("scripts/crossover-reserve.py")
key = reserve["key"]
seen = reserve["used"].copy()
for path in ("clock-cup/openings", "privileged/openings", "represent2/openings",
             "represent2/coverage-starts", "represent2/renewal-starts", "discover/starts"):
    seen.update(key(s[:6]) for s in Path("results/"+path+".txt").read_text().splitlines())
for row in Path("results/tournament/openings.txt").read_text().splitlines()[1:]:
    s = row.split()[-1]
    if len(s) == 6:
        seen.add(key("".join(str(int(c)-1) for c in s)))
rng = random.Random(309001)
panel = []
for _ in range(100000):
    s = "".join(str(rng.randrange(7)) for _ in range(6))
    if key(s) not in seen:
        panel.append(s)
        seen.add(key(s))
        if len(panel) == 512:
            break
assert len(panel) == 512
path = Path("results/championship2/openings.txt")
data = "".join(s+"\n" for s in panel)
if path.exists():
    assert path.read_text() == data
else:
    path.write_text(data)
