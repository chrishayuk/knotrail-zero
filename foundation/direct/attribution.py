"""Fixed population. Strip one stage at a time. No counterfactual game results."""

from freeze import *
from collections import Counter

rows = read(R / "compare.gz")
spec = "".join(k["definition"]["program"] for k in read(R / "fit0.gz")["records"][1:-1])
raw, gate = Model(spec), Guarded(spec)
v = Counter()
records = []
for line, f, b, mine, turn, y, s in rows:
    a = raw.score(line)
    t = gate.score(line)
    order = [3, 2, 4, 1, 5, 0, 6]
    x = max(order, key=a.__getitem__)
    z = max(order, key=t.__getitem__)
    assert mine == (f if t[z] - t[f] <= 5000 else z)
    best = max(x for x in s if x != None)
    available = [j for j in order if a[j] > -100000000]
    v["excludedEveryOptimum"] += all(s[j] != best for j in available)
    v["maskOnly"] += len(available) == 1
    v["topTwoMiss"] += all(
        s[j] != best for j in sorted(available, key=t.__getitem__, reverse=True)[:2]
    )
    for name, i, j in [("guard", x, z), ("defer", z, mine), ("overall", f, mine)]:
        v[name + "Changed"] += i != j
        v[name + "Saved"] += s[i] != best == s[j]
        v[name + "Lost"] += s[i] == best != s[j]
    records.append([x, z, mine, len(available)])
for j in [60, 37]:
    p, bank = read(R / "proof.gz")[j]
    q = unpack(p)
    print(j, raw.score(q), gate.score(q))
save(R / "stages.gz", records)
save(R / "attribution.json", v)
print(v)
