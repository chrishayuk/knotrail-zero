"""Read completed pairs only. No partial score inspection or clock intervention."""

from collections import Counter
import json
from pathlib import Path
import runpy

clock = runpy.run_path(str(Path("work/long/clock.py").resolve()))
stamp = clock["verify"]()
records = sorted(Path("pairs").glob("*.json"))
by_clock = Counter()
work = Counter()
spent = Counter()
with clock["open_engine"]("./audit") as ref:
    for f in records:
        digest, i, t, role, pair = json.loads(f.read_text())
        assert digest == stamp and t in clock["CLOCKS"] and role in clock["ROLES"]
        assert f == clock["filename"](i, t, role) and 0 <= i < 512
        clock["check"](i, t, pair, ref)
        by_clock[t, role] += 2
        for seat, (_, _, log) in enumerate(pair):
            for ply, (n, cpu) in enumerate(log):
                key = t, (role if ply % 2 == seat else "arena")
                work[key] += n
                spent[key] += cpu
print(len(records) * 2, "verified games of 8192")
for (t, role), n in sorted(work.items()):
    print(
        t,
        role,
        (
            by_clock[t, role]
            if role != "arena"
            else sum(by_clock[t, r] for r in clock["ROLES"])
        ),
        n,
        "simulations",
        round(spent[t, role] / 1e6, 3),
        "CPU seconds",
    )
