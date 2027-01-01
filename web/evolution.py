"""The history the Evolution page shows, from what examples/history.rs wrote.

python3 web/evolution.py HISTORY_DIR SITE
Generations are the published players of training seed 101, replay window 6: the
history that Zero Champion's moving average was made from.
"""

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
#: Chosen because each is learned, lost and recovered with long runs. Not typical ones.
STORIES = [
    "601444113113433466136240622",
    "2063225502335530261150351613",
    "05464401242022244213",
    "13133154445103430050",
]


def main():
    source, site = Path(sys.argv[1]), Path(sys.argv[2])
    rows = dict(line.split() for line in (source / "guarantees.txt").read_text().splitlines())
    count = len(next(iter(rows.values())))
    files = site / "public/zero/generations"
    files.mkdir(parents=True, exist_ok=True)
    generations = []
    for g in range(count):
        text = (source / f"gen-{g}.model").read_text()
        shutil.copy(source / f"gen-{g}.model", files / f"{g}.txt")
        generations.append([len(re.findall(r"^move-term", text, re.M)), len(re.findall(r"^term", text, re.M))])
    scores = []
    for line in (ROOT / "results/retention/long.txt").read_text().splitlines():
        w = line.split()
        if w[:2] == ["6", "101"]:
            scores.append([int(w[2]), round(100 * float(w[5]), 2), 2 * int(w[4])])
    ends = [r for r in rows.values()]
    data = dict(
        generations=generations,
        guaranteed=[sum(r[g] == "W" for r in ends) for g in range(count)],
        scores=scores,
        positions=len(rows),
        ever=sum("W" in r for r in ends),
        last=sum(r[-1] == "W" for r in ends),
        recovered=sum(bool(re.search("WF+W", r)) for r in ends),
        stories=[dict(line=s, row=rows[s]) for s in STORIES],
    )
    (site / "src/data/zero").mkdir(parents=True, exist_ok=True)
    (site / "src/data/zero/history.json").write_text(json.dumps(data) + "\n")
    print({k: v for k, v in data.items() if isinstance(v, int)})


main()
