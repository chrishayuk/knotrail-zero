"""Assessment-only provenance. Scores are WDL for the initial red player."""

import sys
import subprocess
import os
import hashlib
from pathlib import Path

sys.path.insert(0, "foundation/night")
from qualification import load, write
from world import choose, replay

src = Path(os.environ.get("PONS_DIR", "../crossover"))
out = Path("work/repair2")
assert (
    hashlib.sha256((src / "7x6.book").read_bytes()).hexdigest()
    == "f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53"
)
cases = {}
for j in range(2):
    d = load(Path(f"foundation/night/results/c{j}.gz"))
    for i, r in enumerate(d["signals"]["rows"]):
        if r["features"] is not None and not r["a"]:
            cases[f"c{j}-{i}"] = r["path"]
assert len(cases) == 57


def solve(lines):
    raw = subprocess.run(
        ["./pons", "-w"],
        cwd=src,
        input="".join(line + "\n" for line in lines),
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    ans = {}
    for line, v in zip(lines, raw.stdout.splitlines(), strict=True):
        key, score = v.rsplit(" ", 1)
        assert key == line
        ans[line] = ((int(score) > 0) - (int(score) < 0)) * (-1) ** len(line)
    return ans


def seq(p):
    return "".join(str(x + 1) for x in p)


for j in range(0, 57, 10):
    dest = out / f"prefix-{j}.json"
    if dest.exists():
        continue
    rows = list(cases.items())[j : j + 10]
    scores = solve(sorted({seq(p[:k]) for _, p in rows for k in range(37)}))
    assert scores[""] == 1
    plans = {}
    extra = set()
    for label, p in rows:
        values = [scores[seq(p[:k])] for k in range(37)]
        assert values[-1] <= 0
        drops = []
        for k, (x, y) in enumerate(zip(values, values[1:])):
            assert x >= y if k % 2 == 0 else x <= y
            if x == 1 and y < 1:
                root = tuple(p[:k])
                b = replay("c", root)
                actions = [choose("c", b, root, h) for h in (0, 1)]
                from world import moves, advance

                paths = [
                    seq(root + (a,)) if moves("c", advance("c", b, a)) else None
                    for a in actions
                ]
                extra.update(t for t in paths if t)
                drops.append(
                    dict(
                        ply=k + 1,
                        observed=p[k] + 1,
                        choices=[a + 1 for a in actions],
                        paths=paths,
                    )
                )
        assert drops
        plans[label] = dict(path=seq(p), values=values, drops=drops)
    more = solve(sorted(extra))
    for r in plans.values():
        for drop in r["drops"]:
            drop["after"] = [more[t] if t else 1 for t in drop.pop("paths")]
    write(dest, plans)
    print(j, "complete")
write(
    out / "origins.json",
    {k: r for j in range(0, 57, 10) for k, r in load(out / f"prefix-{j}.json").items()},
)
