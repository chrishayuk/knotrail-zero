"""Pure standard library. Each opening, including both seats, is a cluster."""

import gzip, json, math
from statistics import stdev, mean
from pathlib import Path
from collections import Counter

r = Path(__file__).resolve().parent / "results"


def get(name):
    return json.loads(gzip.decompress((r / (name + ".gz")).read_bytes()))


def ci(seq):
    v = list(seq)
    w = {6: 2.571, 256: 1.970, 512: 1.965}[len(v)] * stdev(v) / math.sqrt(len(v))
    return [round(x, 5) for x in (mean(v), mean(v) - w, mean(v) + w)]


def points(g):
    return [50 + 25 * (x[1] + y[1]) for x, y in g]


def profile(label):
    raw = get(label)["games"]
    s = [points(x) for x in raw]
    ref = s[-1]
    avg = list(map(mean, zip(*s[:6])))
    delta = [a - b for a, b in zip(avg, ref)]
    wdl = [[sum(v == t for row in g for _, v in row) for t in (1, 0, -1)] for g in raw]
    wins = [
        [
            sum(a[1] == 1 and b[1] != 1 for a, b in zip(x, y))
            for x, y in ((a, b), (b, a))
        ]
        for g in raw[:6]
        for a, b in [(sum(g, []), sum(raw[6], []))]
    ]
    return dict(
        average=ci(avg),
        training=ci(map(mean, s[:6])),
        designated=ci(s[0]),
        F1=ci(ref),
        difference=ci(delta),
        difference_by_fit=ci(mean(q) - mean(ref) for q in s[:6]),
        scores=list(map(mean, s)),
        WDL=wdl,
        new_and_lost=wins,
    )


def attainment(rows):
    def tally(v):
        return [
            sum(z == 1 for z in v),
            sum(b == 0 and z == 1 for z, b in zip(v, ref)),
            sum(b == 1 and z == 0 for z, b in zip(v, ref)),
            sum(z == None for z in v),
        ]

    ref, *alts = zip(*rows)
    t = list(map(tally, alts))
    return dict(
        n=len(ref),
        F1=tally(ref),
        history=t,
        avg=list(map(mean, zip(*t))),
        pct=100 * mean(row[0] for row in t) / len(ref),
    )


def labels(rows):
    return attainment(
        [
            [int(s[j] == max(z for z in s if z is not None)) for j in m]
            for p, t, m, s in rows
        ]
    )


def diagnostic():
    data = get("compare")
    v = {}
    for lo, hi in [(6, 7), (8, 13), (14, 19), (20, 25), (26, 41), (6, 41)]:
        c = Counter()
        for p, a, b, f, turn, y, s in data:
            if not lo <= len(p) <= hi:
                continue
            best = max(t for t in s if t != None)
            c["n"] += 1
            c["changed"] += a != f
            c["repair"] += s[a] < best and s[f] == best
            c["damage"] += s[a] == best and s[f] < best
            for name, j in zip(["F1", "arena", "build"], [a, b, f]):
                c[name] += s[j] < best
                c[name + "-lostWin"] += s[j] < best == 1
            c["chosenWinning"] += turn and s[f] == 1
            c["failedLater"] += turn and s[f] == 1 and y <= 0
        v[str((lo, hi))] = dict(c)
    return v


def summary():
    old = get("labels")
    data = {k: profile(k) for k in ["hold", "native"]}
    data.update(
        accuracy=labels(old),
        excluded=labels([x for x in old if not x[1]]),
        strategy=attainment([[z[1] for z in row] for _, row in get("proof")]),
        practice={
            p.stem: mean(points(get(p.stem)))
            for p in sorted(r.glob("*.gz"))
            if p.stem.startswith(("p2", "p8", "deep-", "mix-", "fit-", "odds"))
        },
    )
    if (r / "compare.gz").exists():
        data["onPolicy"] = diagnostic()
    return data


if __name__ == "__main__":
    d = summary()
    for a, z in d.items():
        print(a, z)
    p = r / "summary.json"
    if p.exists():
        assert json.loads(p.read_text()) == d
    else:
        p.write_text(json.dumps(d, indent=2, sort_keys=True) + "\n")
