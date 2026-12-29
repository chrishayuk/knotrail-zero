"""Cross-check evidence integrity, clock counts, opening overlap and solver swings."""

import csv
from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import mean

data = Path("search-study/data")
reserve = runpy.run_path("scripts/crossover-reserve.py")
key = reserve["key"]
starts = (data / "openings.txt").read_text().splitlines()
keys = {key(s) for s in starts}
assert len(keys) == len(starts) == 128 and not keys & reserve["used"]
for cup in ("clock-cup", "championship2"):
    for row in Path(f"results/{cup}/protocol.sha256").read_text().splitlines():
        digest, path = row.split(maxsplit=1)
        assert sha256(Path(path).read_bytes()).hexdigest() == digest, path
    assert keys.isdisjoint(
        map(key, Path(f"results/{cup}/openings.txt").read_text().splitlines())
    )

prior = set()
for path in (
    "privileged/openings",
    "represent2/openings",
    "represent2/coverage-starts",
    "represent2/renewal-starts",
    "discover/starts",
):
    prior.update(
        key(s[:6]) for s in Path(f"results/{path}.txt").read_text().splitlines()
    )
for row in Path("results/tournament/openings.txt").read_text().splitlines()[1:]:
    s = row.split()[-1]
    if len(s) == 6:
        prior.add(key("".join(str(int(c) - 1) for c in s)))
idx = [i for i, s in enumerate(starts) if key(s) not in prior]
print(len(idx), "openings outside the additional earlier panels")
ref = runpy.run_path("scripts/cup-audit.py")


def clocks(folder):
    with (folder / "sensitivity.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "ms arm stricter_pairs score delta low high zero_cpu_s arena_cpu_s".split()
        )
        for t in [25, 100]:
            for a in [2, 3, 4]:
                text = (folder / f"games-{a}-{t}.txt").read_text()
                p, _, cost = ref["clock"](text, t, starts)
                assert len(p) == 256
                scores = ref["score"](p)
                if a == 2:
                    base = scores
                diff = [scores[i] - base[i] for i in idx]
                writer.writerow(
                    [
                        t,
                        a,
                        len(idx),
                        round(mean(scores[i] for i in idx), 4),
                        *ref["interval"](diff),
                        *(round(sum(c) * 1e-6, 3) for c in reversed(cost)),
                    ]
                )


def outcomes():
    rows = json.loads(Path("work/crossover/pons.json").read_bytes())["positions"]
    with (data / "phase.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "arm simulations stones count both_correct rescued overturned both_wrong win_to_loss".split()
        )
        for a in range(2, 8):
            actions = (data / f"moves-{a}.txt").read_text().splitlines()
            for j, n in enumerate([1, 10, 30, 100, 1000], 1):
                for low, high in [(0, 11), (12, 25), (26, 41)]:
                    c = [0] * 4
                    severe = 0
                    for line, r in zip(actions, rows, strict=True):
                        if low <= len(r["moves"]) <= high:
                            z = [(x > 0) - (x < 0) for x in r["scores"]]
                            d, g = z[int(line[0])], z[int(line[j])]
                            c[int(d != max(z)) + 2 * int(g != max(z))] += 1
                            severe += d == 1 and g == -1
                    writer.writerow([a, n, f"{low}-{high}", sum(c), *c, severe])


for folder in (data / "initial", data):
    if (folder / "scores.csv").exists():
        clocks(folder)
if (data / "exam.csv").exists():
    outcomes()
