"""Select openings by board identity. No examination or opponent outputs."""

import random
import runpy
from pathlib import Path

if __name__ == "__main__":
    last = runpy.run_path("scripts/privileged_starts.py", run_name="__main__")
    prior = last["prior"]
    used = last["used"].copy()
    rng = random.Random(306010)
    starts = []
    for _ in range(500000):
        s = "".join(str(rng.randrange(7)) for _ in range(6))
        k = prior["key"](s)
        if k not in used:
            starts.append(s)
            used.add(k)
            if len(starts) == 512:
                break
    assert len(starts) == 512
    path = Path("results/represent/openings.txt")
    if path.exists():
        assert starts == path.read_text().splitlines()
    else:
        path.write_text("\n".join(starts) + "\n")
