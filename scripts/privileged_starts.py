"""Select openings by board identity. No examination or opponent outputs."""

import random
import runpy
from pathlib import Path

if __name__ == "__main__":
    prior = runpy.run_path("scripts/investigate_starts.py")
    used = prior["used"].copy()
    rng = random.Random(305033)
    starts = []
    for _ in range(500000):
        s = "".join(str(rng.randrange(7)) for _ in range(6))
        k = prior["key"](s)
        if k not in used:
            starts.append(s)
            used.add(k)
            if len(starts) == 1024:
                break
    assert len(starts) == 1024
    path = Path("results/privileged/openings.txt")
    if path.exists():
        assert starts == path.read_text().splitlines()
    else:
        path.write_text("\n".join(starts) + "\n")
