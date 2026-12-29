"""Sample six-ply starts by board, holding out both colours and mirrors."""

import random
import runpy
from pathlib import Path
import subprocess

import numpy as np

base = Path("search-study/data")
reserve = runpy.run_path("scripts/crossover-reserve.py")
key, used = reserve["key"], reserve["used"]
for name in ("clock-cup", "championship2"):
    used.update(map(key, Path(f"results/{name}/openings.txt").read_text().splitlines()))
rng = random.Random(2900129)
unique = []
while len(unique) < 4224:
    s = "".join(str(rng.randrange(7)) for _ in range(6))
    if key(s) not in used:
        used.add(key(s))
        unique.append(s)
(base / "openings.txt").write_text("\n".join(unique[:128]) + "\n")
with Path("work/search/features.txt").open("w") as f:
    subprocess.run(
        ["search-study/target/release/search-study", "0"],
        input="\n".join(unique[128:]),
        text=True,
        stdout=f,
        check=True,
    )
data = np.loadtxt("work/search/features.txt")
x, y = data[:, :-1], data[:, -1]
w = np.linalg.solve(x.T @ x + 10 * np.eye(x.shape[1]), x.T @ y)
print(len(x), "self-play states")
np.savetxt(base / "value.txt", w)
