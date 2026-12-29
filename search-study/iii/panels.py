"""Administrative split generator. Neither solver scores nor reserved boards are exported."""

import random
import runpy
import json
import hashlib
from pathlib import Path
from itertools import product

base = Path("work/iii")
base.mkdir(exist_ok=True, parents=True)
assert Path("results/crossover/reserve.sha256").is_file()
scope = runpy.run_path("scripts/crossover-reserve.py")
key, used = scope["key"], scope["used"].copy()
for p in [
    "results/championship2/openings.txt",
    "results/clock-cup/openings.txt",
    "search-study/data/openings.txt",
    "results/discover/starts.txt",
]:
    used.update(key(s[:6]) for s in Path(p).read_text().splitlines())
# One global identity embargo, independent of outcome. Split by the opening as well.
blocked = used | {
    key(r["moves"])
    for r in json.loads(Path("work/crossover/pons.json").read_text())["positions"]
}
bykey = {}
for digits in product("0123456", repeat=6):
    s = "".join(digits)
    k = key(s)
    if k not in used:
        bykey.setdefault(k, []).append(s)
print("unique available", len(bykey))
keys = sorted(bykey)
random.Random(291226).shuffle(keys)


def write(name, rows):
    data = "".join(r + "\n" for r in rows)
    p = base / (name + ".txt")
    if p.exists():
        assert p.read_text() == data
    else:
        p.write_text(data)
    print(name, len(rows), hashlib.sha256(data.encode()).hexdigest())


write("blocked", ["/".join(k) for k in sorted(blocked)])
for i, name in enumerate(
    ["a", "b", "c", "validate", "fresh", "shift", "clock", "verify", "final"]
):
    rng = random.Random(420010 + i)
    write(name, [rng.choice(bykey[k]) for k in keys[i::9]])
