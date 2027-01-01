"""Othello-only export of pilot outcomes. Check legal paths, scores and published intervals."""

import csv
import gzip
import statistics
import json
import math
import sys
from pathlib import Path
from collections import defaultdict, Counter

sys.path.insert(0, "search-study/iii")
from reversi_audit import check

p = Path("othello-web")
s = Path("search-study/twin/results")


def read(f):
    return list(csv.DictReader((s / f).open()))


mapping = dict(
    Direct="direct0",
    Guided="guided",
    Value="leaf",
    Champion="champion",
    Consolidated="consensus",
)
published = {
    (mapping[r["entrant"]], r["format"], r["opponent"]): r
    for r in read("standings.csv")
    if r["game"] == "ot" and r["format"] != "clock"
}
published.update(
    {("value", r["format"], r["opponent"]): r for r in read("reference.csv")}
)
paths = (s / "ot-starts.txt").read_text().splitlines()
assert len(set(paths)) == 96
games = defaultdict(dict)
records = []


def add(key, i, seat, z, path, prefix, seed):
    assert path.startswith(prefix) and check(path, seat, None) == z
    panel = games[key]
    assert (i, seat) not in panel
    panel[i, seat] = z
    records.append([key[0], seed, seat, len(prefix) // 2, path, key[2], z, key[1], i])


for tag in ["ot", "ref"]:
    for kind in ["core", "deep", "standard", "external"]:
        for row in gzip.open(s / f"{tag}-{kind}.gz", "rt"):
            arm, opp, i, seat, z, path, *ticks = row.split()
            arm, i, seat, z = map(int, (arm, i, seat, z))
            key = ("value" if tag == "ref" else list(mapping.values())[arm], kind, opp)
            start = "" if kind == "standard" else paths[i]
            assert len(ticks) * 2 + len(start) == len(path)
            for tick, m in enumerate(bytes.fromhex(path[len(start) :])):
                sims = int(ticks[tick].split("/")[0])
                assert sims == (
                    0
                    if m == 64
                    else (100 if arm in (1, 2, 3) else 0)
                    if tick % 2 == seat
                    else (int(opp) if opp.isdigit() else 0)
                )
            add(key, i, seat, z, path, start, 700000 + 2 * i + seat)
for key, arm, seat, z, path in csv.reader(
    gzip.open(s / "../../iv/results/channels/repeat-0.gz", "rt")
):
    if arm == "5":
        add(
            ("persistence", "repeat", "30"),
            int(key) - 4000,
            int(seat),
            int(z),
            path,
            path[:32],
            int(key) * 2 + int(seat),
        )
c = s / "../../consume/results"
starts = (c / "course-starts.txt").read_text().splitlines()
for j in range(32):
    if j % 4 >= 2:
        continue
    for t, line in enumerate(gzip.open(c / f"depth-0-{j}.gz", "rt")):
        i = 64 * j + t // 2
        path = starts[i] + line.split()[-1]
        add(
            ("graph", "course", "100"),
            j // 4 * 128 + (j % 4) * 64 + t // 2,
            t % 2,
            check(path, t % 2, None),
            path,
            starts[i],
            883000 + 2 * i + t % 2,
        )
rows = []
for key, d in sorted(games.items()):
    id, kind, opp = key
    pair = [(d[i, 0] + d[i, 1]) / 4 for i in range(len(d) // 2)]
    assert len(d) == 2 * len(pair)
    n = len(pair)
    avg = statistics.mean(pair)
    err = (
        1.96 * statistics.stdev(pair) / math.sqrt(n)
        if n >= 24 and len(set(pair)) > 1
        else math.sqrt(math.log(40) / (2 * n))
    )
    stats = [round(100 * v, 3) for v in (avg, max(0, avg - err), min(1, avg + err))]
    if key in published:
        r = published.pop(key)
        assert len(d) == int(r["games"]) and all(
            abs(float(r[k]) - v) < 0.0011 for k, v in zip(("pct", "low", "high"), stats)
        ), (key, r, stats)
    else:
        assert kind in ("repeat", "course")
    counts = Counter(d.values())
    rows.append(
        dict(
            player=id,
            format=kind,
            opponent=opp,
            games=len(d),
            wins=counts[2],
            draws=counts[1],
            losses=counts[0],
            pct=stats[0],
            low=stats[1],
            high=stats[2],
            simulations=100 if id in ("leaf", "guided", "champion") else 0,
        )
    )
assert not published
endgames = [
    dict(player=mapping[r.pop("player")], **{k: float(v) for k, v in r.items()})
    for r in read("ot-optimal.csv")
]
(p / "v1/data/benchmarks.json").write_text(
    json.dumps(dict(matches=rows, endgames=endgames), indent=1) + "\n"
)
(p / "evidence/paths.json.gz").write_bytes(
    gzip.compress(json.dumps(records, separators=(",", ":")).encode(), mtime=0)
)
print(len(records), "completed transcripts verified", len(rows), "comparisons")
(p / "local").mkdir(exist_ok=True)
(p / "local/exam.json").write_text(
    json.dumps(
        [
            [
                x["path"],
                {name: int(x[k]) for k, name in mapping.items()},
                list(map(int, x["exact"].split())),
            ]
            for x in read("ot-exam.csv")
        ]
    )
)
