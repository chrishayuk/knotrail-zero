"""Filter opening identities only. Do not export evaluation answers to training."""

from pathlib import Path
import random
import runpy

out = Path("results/structure")
res = runpy.run_path("scripts/crossover-reserve.py")
key = res["key"]
used = res["used"].copy()
for study in ("clock-cup", "zero-iii"):
    used.update(
        key(s) for s in Path("results", study, "openings.txt").read_text().splitlines()
    )
for seed in range(301001, 301004):
    used.update(
        key(s.split()[1][:6])
        for s in Path(f"work/zero-iii/path-{seed}.txt").read_text().splitlines()
    )
for name, seed, n in [("families", 302012, 256), ("championship", 302016, 512)]:
    rng = random.Random(seed)
    lines = []
    for _ in range(500000):
        s = "".join(str(rng.randrange(7)) for _ in range(6))
        k = key(s)
        if k in used:
            continue
        used.add(k)
        lines.append(s)
        if len(lines) == n:
            break
    assert len(lines) == n
    f = out / f"{name}.txt"
    if f.exists():
        assert f.read_text().splitlines() == lines
    else:
        f.write_text("\n".join(lines) + "\n")
