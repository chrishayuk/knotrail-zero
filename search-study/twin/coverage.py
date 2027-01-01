"""Count planned matches once even when the historical Direct control is replayed."""

from shared import out
import gzip
import csv
from collections import Counter


def rows(p):
    for r in gzip.open(out / p, "rt"):
        yield r.split()


with (out / "standings.csv").open() as f:
    counts = Counter()
    for row in csv.DictReader(f):
        counts[row["game"]] += int(row["games"])
assert counts == {"ot": 3512, "c4": 5896}, counts
seen = {}
for budget in (100, 300):
    for i, k, s, z, path in rows(f"replicas-{budget}.gz"):
        seen[str(budget), i, k, s] = (z, path)
assert len(seen) == 640
n = 0
repeat = 0
for kind in ["core", "deep", "external", "standard"]:
    for _, o, i, s, z, path, *_ in rows(f"ref-{kind}.gz"):
        if kind == "core" and o in ("100", "300"):
            assert seen[o, i, "1", s] == (z, path)
            repeat += 1
        else:
            n += 1
assert (n, repeat) == (368, 320)
assert sum(counts.values()) + n + len(seen) == 10416
print("10,416 match assignments, 320 duplicate checks excluded")

# Check displayed percentages against the records before committing a report.
from shared import here  # noqa: E402

if (here / "README.md").exists() and out == here / "results":
    summary = list(csv.DictReader((out / "standings.csv").open()))
    top = list(csv.DictReader((out / "reference.csv").open()))
    order = [
        "random",
        "30",
        "100",
        "300",
        "1000",
        "3000",
        "10000",
        "ab",
        "edax1",
        "edax3",
        "net",
    ]
    top.sort(
        key=lambda x: 11 if x["format"] == "standard" else order.index(x["opponent"])
    )
    lines = [
        r.strip("|").split("|")
        for r in (here / "README.md").read_text().splitlines()
        if r.startswith("|") and r[1] not in "-OM"
    ]
    for row, r in zip(lines[:12], top, strict=True):
        assert int(row[1]) == int(r["games"])
        measured = [r["pct"]]
        for arm in ("Direct", "Consolidated", "Guided", "Value", "Champion"):
            (item,) = [
                x
                for x in summary
                if x["entrant"] == arm
                and x["format"] == r["format"]
                and x["opponent"] == r["opponent"]
            ]
            measured.append(item["pct"])
        for val, z in zip(row[2:], measured, strict=True):
            assert abs(float(val) - float(z)) < 0.0051, (row, z)
    print("Main Othello table matches recorded percentages.")
