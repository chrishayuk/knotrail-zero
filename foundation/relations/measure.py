from base import *
from check import signature
from audit8 import get as tape
from statistics import mean, stdev
import tempfile, subprocess
from collections import Counter, defaultdict
from operator import or_
from functools import reduce

read = get
heads = ["absolute", "relative", "overlap", "hierarchy"]
names = (
    ["conditional", "fixed", "random", "shallow", "exhaustive"]
    + heads
    + ["zero_" + s for s in heads]
)


def interval(mat):
    x = list(map(mean, zip(*mat, strict=True)))
    n = len(x)
    assert n in (160, 320)
    w = stdev(x) * (1.975 if n == 160 else 1.968) / n**0.5
    return [round(v, 5) for v in (mean(x), mean(x) - w, mean(x) + w)]


def games():
    starts = read("starts")
    logs = []
    assert len(set(signature(p[:6]) for p in starts)) == 320
    mats = {k: [] for k in names}
    out = {}
    for h in range(6):
        gs = read(f"games{h}")
        for k, rows in zip(names, gs, strict=True):
            vals = []
            c = out.setdefault(k, Counter())
            for p, pair in zip(starts, rows, strict=True):
                logs.append("R " + bytes(map(int, p)).hex())
                vals.append(50 + 25 * sum(x[1] for x in pair))
                for seat, (s, y, tr) in enumerate(pair):
                    logs.append(
                        "G " + bytes(map(int, s)).hex() + " " + str(y * (-1) ** seat)
                    )
                    c["WDL"[1 - y]] += 1
                    for j, (a, t) in zip(range(seat, len(s), 2), tr, strict=True):
                        c["turns"] += 1
                        c["different"] += a != int(s[j])
                        c["committed"] += bool(t)
            mats[k].append(vals)
    results = {}
    for k, mat in mats.items():
        results[k] = dict(
            totals=out[k],
            all=interval(mat),
            panels=[interval([v[j : j + 160] for v in mat]) for j in (0, 160)],
            build0=[mean(mat[0][j : j + 160]) for j in (0, 160)],
            fits=list(map(mean, mat)),
            paired_advantage_of_conditional=interval(
                [
                    [a - b for a, b in zip(u, v)]
                    for u, v in zip(mats["conditional"], mat)
                ]
            ),
        )
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "grid"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", here.parent / "rc2/cscan.rs", "-o", exe],
            check=True,
        )
        results["verified"] = subprocess.check_output(
            [exe], input="\n".join(logs) + "\n", text=True
        ).strip()
    return results


def grade():
    ys = get("relationsGrades")
    ps = get("roots")
    raw = get("actions0")
    origins = set()
    for h in range(6):
        for rows in [old(f"proof{h}"), *tape(f"tape{h}")]:
            origins.update(signature(p[:6]) for p, *_ in rows)
    novel = {i for i, p in enumerate(ps) if signature(p[:6]) not in origins}
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "ceiling"
        subprocess.run(
            ["clang++", "-O3", "-std=c++17", parent / "quiet/ceiling.cpp", "-o", exe],
            check=True,
        )
        rows = subprocess.check_output(
            [exe],
            input="".join(f"{p} {a}\n" for p, (a, *_) in zip(ps, raw, strict=True)),
            text=True,
        ).splitlines()
    outside = set()
    err = set()
    for i, (p, row, (a, *_), y) in enumerate(zip(ps, rows, raw, ys, strict=True)):
        q, *v = row.split()
        assert q == p
        if y[a] < max(x for x in y if x != None):
            err.add(i)
            if max(map(int, v[-2:])) < 0:
                outside.add(i)
    out = {}
    examples = []
    for j, k in enumerate(names + ["force_" + s for s in heads]):
        c = Counter()
        ids = set()
        for h in range(6):
            data = panels[h]
            for i, ((a, m, hits), y) in enumerate(zip(data, ys, strict=True)):
                assert a == raw[i][0]
                b = m[j]
                if j < 5:
                    found = [r for r in hits if r[7] >> j & 1]
                    for d, x, *_ in found:
                        assert y[x if d < 0 else d] == (1 if d < 0 else -1)
                    if found and found[0][0] < 0:
                        assert b == found[0][1]
                        c["wins"] += 1
                        rr = [r for r in found if r[0] < 0 and r[1] == b]
                        need = rr[0][-1]
                        mixed = not any(r[6] == need for r in rr)
                        deep = reduce(or_, [r[6] for r in rr if r[3] < 0], 0) != need
                        essential = sorted(
                            u
                            for u in {r[5] for r in rr}
                            if reduce(or_, [r[6] for r in rr if r[5] != u], 0) != need
                        )
                        c["mixed"] += mixed
                        c["requires_deep"] += deep
                        c["multiple_rules"] += len(essential) > 1
                        if j == 0 and len(essential) > 1 and mixed:
                            examples.append(
                                [
                                    int(y[b] > y[a]),
                                    int(i in novel),
                                    int(deep),
                                    i,
                                    h,
                                    essential,
                                ]
                            )
                    if any(r[0] >= 0 for r in found):
                        c["veto"] += 1
                assert y[b] != None
                if y[b] == max(x for x in y if x != None):
                    c["optimal"] += 1
                if b == a:
                    continue
                c["changes"] += 1
                w = "gain" if y[b] > y[a] else "loss" if y[b] < y[a] else "neutral"
                c[w] += 1
                if i in novel:
                    c["novel_" + w] += 1
                if i in outside:
                    c["outside_" + w] += 1
                if w == "gain":
                    ids.add(i)
        c["unique"] = len(ids)
        out[k] = c
        print(
            k,
            *[
                c[s]
                for s in [
                    "changes",
                    "gain",
                    "loss",
                    "unique",
                    "outside_gain",
                    "novel_gain",
                    "novel_loss",
                    "wins",
                    "multiple_rules",
                ]
            ],
        )
    print(
        "errors",
        len(err),
        len(outside),
        "examples",
        len(examples),
        sorted(examples, reverse=True)[:4],
    )
    return dict(
        errors=len(err),
        outside=len(outside),
        novel=len(novel),
        novel_errors=len(err & novel),
        counts=out,
        examples=sorted(examples, reverse=True),
    )


if __name__ == "__main__":
    gs = games()
    for k in names:
        print(k, gs[k]["all"], [z[0] for z in gs[k]["panels"]])
    print(gs["verified"])
    save("summary", gs)
    panels = [get(f"actions{h}") for h in range(6)]
    save("grades", grade())
