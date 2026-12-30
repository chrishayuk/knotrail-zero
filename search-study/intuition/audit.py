"""Check acquisition isolation, traces of admission and count identities."""

from record import value, out
from streams import unpack
from games import replay
from rounds import state
from compare import sym
import json
import csv

seen = set()
for k in range(3):
    for r in (value.previous.out / f"practice-{k}.txt").read_text().splitlines():
        p = [m if m < 64 else -1 for m in bytes.fromhex(r)]
        seen.add(sym(*state(*replay(8, p))))
    admissions = json.loads((out / f"admissions-{k}.json").read_text())
    for groups in admissions.values():
        assert len(groups) == 5
        for g in groups:
            assert len(set(g)) == len(g) == 768 and min(g) >= 0 and max(g) < 1536
    for t in range(5):
        p, _ = unpack(f"batch-{k}-{t}")
        assert len(p) == 2048
        seen.update(sym(*x) for x in p)
for label, n in [("uniform", 4096), ("shift", 1024)]:
    p, _ = unpack(label)
    keys = {sym(*x) for x in p}
    assert len(keys) == n and not seen.intersection(keys)
    seen.update(keys)
for r in csv.DictReader((out / "headroom.csv").open()):
    assert (
        sum(int(r[k]) for k in ["local_only", "both", "other_only"])
        == int(r["union"])
        == int(r["n"]) - int(r["neither"])
    )
prior = {}
for row in csv.DictReader((out / "cycles.csv").open()):
    key = row["family"], row["arm"]
    hit = int(row["optimal"])
    if key[1] != "removed":
        assert hit == prior.get(key, hit) + int(row["new"]) + int(
            row["recovered"]
        ) - int(row["lost"])
        prior[key] = hit
print("Admission counts, held-out symmetries and paired tables verified.")
