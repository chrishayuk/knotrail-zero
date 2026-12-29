"""Filter by board and mirror through previous reservations. No games played."""

import random
import runpy
from pathlib import Path
from privileged_data import key, save

root = Path("results/represent2")
if __name__ == "__main__":
    prior = runpy.run_path("scripts/represent_more_starts.py")
    used = prior["used"].copy()
    rng = random.Random(307010)
    starts = []
    for _ in range(500000):
        s = "".join(str(rng.randrange(7)) for _ in range(6))
        k = key(s)
        if k not in used:
            starts.append(s)
            used.add(k)
            if len(starts) == 512:
                break
    print(len(starts))
    assert len(starts) == 512
    save(root / "openings.txt", "\n".join(starts) + "\n")
