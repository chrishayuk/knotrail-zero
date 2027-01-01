"""The leaderboard's figures, from the archived tournament. python3 web/board.py SITE"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rows = json.loads((ROOT / "arena/Players/tournament.json").read_text())


def cell(x):
    n = x["wins"] + x["draws"] + x["losses"]
    return dict(score=round(100 * (x["wins"] + x["draws"] / 2) / n, 2), low=round(x["lower"], 1), high=round(x["upper"], 1), games=n)


table = {}
for x in rows:
    if x["event"] != "screen":
        table.setdefault(x["id"], dict(id=x["id"], name=x["name"], source=x["source"], track=x["track"], events={}))["events"][x["event"]] = cell(x)
league = sorted((t for t in table.values() if "league" in t["events"]), key=lambda t: -t["events"]["league"]["score"])
with open(ROOT / "results/crossover/clock.csv") as f:
    clocks = list(csv.DictReader(f))
(Path(sys.argv[1]) / "src/data/zero/board.json").write_text(json.dumps(dict(players=league), indent="\t") + "\n")
print(len(league), [(t["id"], t["name"], t["events"]["league"]["score"]) for t in league])
print(clocks[0], len(clocks))
