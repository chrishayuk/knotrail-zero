"""The finished championship, for the site. python3 web/championship.py SITE

Copies the record as it is and folds its tables into one file. It measures nothing.
tests/zero.test.ts on the site plays every game again and compares the tables with it.
"""

import csv
import json
import shutil
import sys
from pathlib import Path

CUP = Path(__file__).resolve().parent.parent / "results/clock-cup"
site = Path(sys.argv[1])
out = site / "public/zero/championship"
out.mkdir(parents=True, exist_ok=True)
for name in ("protocol.md", "openings.txt", "scores.csv", "timing.csv", "changes.csv", "paired.csv"):
    shutil.copyfile(CUP / name, out / name)
for path in CUP.glob("games-*.txt"):
    shutil.copyfile(path, out / path.name)

rows = lambda name: list(csv.DictReader((CUP / name).open()))
timing = {r["ms"]: r for r in rows("timing.csv")}
matches = []
for r in rows("scores.csv"):
    t = timing.get(r["budget"])
    matches.append(
        dict(
            id=r["budget"],
            **{k: int(r[k]) for k in ("games", "wins", "draws", "losses")},
            **{k: float(r[k]) for k in ("low", "high")},
            score=float(r["pct"]),
            first=float(r["first_pct"]),
            second=float(r["second_pct"]),
            pairs=[int(r["pair_75"]) + int(r["pair_100"]), int(r["pair_50"]), int(r["pair_0"]) + int(r["pair_25"])],
            sims=t and [float(t["guided_median_sims"]), float(t["arena_median_sims"])],
        )
    )
(site / "src/data/zero/championship.json").write_text(json.dumps(matches, indent="\t") + "\n")
