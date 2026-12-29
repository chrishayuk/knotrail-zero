"""THINK-001. Diagnose existing choices. No training or additional games."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path

base = Path("search-study/data")
raw = Path("work/crossover/pons.json").read_bytes()
assert (
    sha256(raw).hexdigest()
    == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
)
rows = json.loads(raw)["positions"]
moves = (base / "moves-2.txt").read_text().splitlines()
assert len(rows) == len(moves) == 6705
trace = json.loads((base / "overthinking.json").read_text())
example = rows[201]
assert trace["opening"] == [int(x) + 1 for x in example["moves"]] == [2, 1, 4]
assert [i + 1 for i, z in enumerate(example["scores"]) if z > 0] == [4]
assert all(z < 0 for i, z in enumerate(example["scores"]) if i != 3)
assert len(trace["visits"]) == 9999
assert trace["choices"] == [[1, 4], [282, 3], [8338, 4]]
for row in csv.DictReader((base / "trace.csv").open()):
    if row["board"] == "103" and row["arm"] == "2":
        n = int(row["sims"])
        assert trace["visits"][: n - 1].count(str(1 + int(row["column"]))) == int(
            row["visits"]
        )
        assert (
            max(c for c in trace["choices"] if c[0] <= n)[1] == int(row["chosen"]) + 1
        )

totals = defaultdict(Counter)
phase = defaultdict(Counter)
right = 0
for line, row in zip(moves, rows, strict=True):
    direct, _, ten, thirty, now, later = line
    # Define groups using only information available by simulation 100.
    history = "same" if ten == thirty == now else "changed"
    agree = "same" if direct == now else "different"
    scores = [(x > 0) - (x < 0) for x in row["scores"]]
    best = max(scores)
    before, after, first = (scores[int(x)] == best for x in [now, later, direct])
    right += before
    ply = len(row["moves"])
    band = "0-11" if ply <= 11 else "12-25" if ply <= 25 else "26-41"
    for group in [band, "all"]:
        phase[group].update(
            n=1,
            extended=history == "changed",
            net=int(after) - int(before),
            selected_net=(int(after) - int(before)) if history == "changed" else 0,
        )
    for k in [(history, agree), (history, "all"), ("all", agree), ("all", "all")]:
        totals[k].update(
            n=1,
            move_change=now != later,
            corrected=after and not before,
            spoiled=before and not after,
            direct_rescue=first and not before,
            direct_damage=before and not first,
        )
assert (
    totals["all", "all"]["corrected"] == 209 and totals["all", "all"]["spoiled"] == 82
)
with (base / "think.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    fields = [
        "n",
        "move_change",
        "corrected",
        "spoiled",
        "direct_rescue",
        "direct_damage",
    ]
    w.writerow(["choices_10_30_100", "direct_vs_100", *fields])
    for key, counts in sorted(totals.items()):
        w.writerow([*key, *(counts[name] for name in fields)])

# Equal counts of continued searches. A random subset has the population
# mean net gain in expectation. These are simulated allocations, not CPU time.
assert right == 6129
with (base / "allocation.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        ["stones", "boards", "extended", "net_all", "net_selected", "expected_uniform"]
    )
    for band, counts in sorted(phase.items()):
        n, k = counts["n"], counts["extended"]
        w.writerow(
            [
                band,
                n,
                k,
                counts["net"],
                counts["selected_net"],
                round(counts["net"] * k / n, 4),
            ]
        )
c = phase["all"]
print(
    "Correct, percent and mean simulations",
    right + c["selected_net"],
    100 * (right + c["selected_net"]) / c["n"],
    100 + 900 * c["extended"] / c["n"],
)
