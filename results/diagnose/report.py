"""The older exam and the probe, by group. Adds to summary.json."""
import csv, gzip, json, random, sys
from collections import defaultdict
sys.path.insert(0, "results/diagnose")
from board import *

p = Path("results/diagnose/summary.json")
out = json.loads(p.read_text())
NUM = {"L": -1, "D": 0, "W": 1, "X": None}
values = {k: [NUM[c] for c in v] for k, _, v in (l.split() for l in gzip.open(WORK / "values.gz", "rt"))}
mine = set()
for _, names, opening, line in games():
    if "zero" in names:
        mine |= {key(line[:i])[0] for i in range(len(opening), len(line)) if i % 2 == names.index("zero")}
exam = [l.split() for l in open(WORK / "exam.txt")]
keys = [key(r[0])[0] for r in exam]
# The older exam was solved by Zero's own solver. Pons' must agree on the move that was played.
for r, v in zip(exam, solve([r[0] for r in exam])):
    assert (sign(v[int(r[1])]) == max(sign(x) for x in v if x is not None)) == (r[2] == "1")
pct = lambda xs: round(100 * sum(xs) / len(xs), 2)
out["older_exam"] = dict(
    positions=len(exam), distinct=len(set(keys)), kept=sum(r[2] == "1" for r in exam),
    percent=pct([r[2] == "1" for r in exam]), random=pct([float(r[3]) for r in exam]),
    met_by_zero=sum(k in mine for k in keys), met_by_anyone=sum(k in values for k in keys))


def right(line, m):
    k, turned = key(line)
    v = values[k][::-1] if turned else values[k]
    return v[m] == max(x for x in v if x is not None)


rows = {key(l)[0]: (l, int(a), int(b), int(c), int(d)) for l, a, b, c, d in (r.split() for r in open(WORK / (sys.argv[1] if len(sys.argv) > 1 else "probe.txt")))}
groups = {}
for r in csv.DictReader(gzip.open("results/diagnose/mistakes.csv.gz", "rt")):
    k = key(r["before"])[0]
    groups.setdefault((k, r["group"]), r)
probe = {}
for name in ("tactic", "opening", "parity", "other", "all"):
    at = [k for k, g in groups if name in (g, "all")]
    at = list(dict.fromkeys(at))
    chance = []
    for k in at:
        v = [x for x in values[k] if x is not None]
        chance.append(sum(x == max(v) for x in v) / len(v))
    probe[name] = dict(mistakes=len(at), held_out=pct([right(rows[k][0], rows[k][2]) for k in at]),
                       included=pct([right(rows[k][0], rows[k][3]) for k in at]), random=pct(chance),
                       beyond=sum(rows[k][4] for k in at))
decided = [r for k, r in rows.items() if k in mine]
probe["open decisions of Zero"] = dict(
    positions=len(decided), player=pct([right(r[0], r[1]) for r in decided]), held_out=pct([right(r[0], r[2]) for r in decided]),
    included=pct([right(r[0], r[3]) for r in decided]),
    repaired=sum(not right(r[0], r[1]) and right(r[0], r[2]) for r in decided),
    broken=sum(right(r[0], r[1]) and not right(r[0], r[2]) for r in decided))
out["probe" + (sys.argv[2] if len(sys.argv) > 2 else "")] = probe
p.write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out["older_exam"]))
for k, v in probe.items():
    print(k, json.dumps(v))
