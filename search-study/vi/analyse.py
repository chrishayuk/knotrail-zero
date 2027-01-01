"""Regenerate all trajectories and paired primary/secondary contrast summaries."""

import io
import csv
from statistics import mean
from measure import check, load, pred, interval
from data import out, w, put, freeze, read
from run import ARMS
from freeze import lock


def history(k, arm, n=32):
    return load(f"run-{k}-{arm}-{n}.json.gz")


def spend(k, arm, n=32, i=10):
    c = costs[f"run-{k}-{arm}-{n}.json.gz"]
    return c["assembly"] + sum(r[0] for r in c["init"] + c["cycle"][:i])


def play(k):
    z = load("margins.json.gz")[str(k)]

    def score(v):
        u = [1 + (x > 0) - (x < 0) for x in v]
        return [(x + y) / 4 for x, y in zip(u[::2], u[1::2])]

    return {m: score(v) for m, v in z.items()}


def contrast(d1, d2, scale=100, clusters=True):
    delta = [
        [scale * (x - y) for x, y in zip(a, b, strict=True)]
        for a, b in zip(d1, d2, strict=True)
    ]
    res = []
    for g in [delta[:6], delta[6:]]:
        means = list(map(mean, g))
        z = dict(
            histories=interval(means),
            better=sum(m > 0 for m in means),
            differences=[round(m, 6) for m in means],
        )
        if clusters:
            z["positions"] = interval(list(map(mean, zip(*g))))
        res.append(z)
    return res


def trace(k, arm, prediction, proof, paid):
    run = history(k, arm)
    c = costs[f"run-{k}-{arm}-32.json.gz"]
    seen = set()
    prev = set()
    offers = accepted = 0
    for i, r in enumerate(run):
        name = f"{arm}.{i}"
        offers += r.get("n", 0)
        accepted += int(i > 0 and r["selected"] != 99)
        accuracy, flags, _ = proof[name]
        now = {j for j, b in enumerate(flags) if b}
        if not i:
            original = now
            prev = now
            seen = now
        first = now - seen
        recovered = (now - prev) & seen
        lost = prev - now
        assert len(now) == len(prev) - len(lost) + len(first) + len(recovered)
        gates = [x for x in r["terms"] if x[3] >= 0]
        depths = []
        for t in r["terms"]:
            depths.append(1 if t[3] < 0 else depths[t[3]] + 1)
        yield dict(
            k=k,
            arm=arm,
            cycle=i,
            accepts=accepted,
            rate=r.get("selected", ""),
            terms=len(depths),
            depth=max(depths, default=0),
            gates=len(gates),
            new_parents=sum(t[4] >= 1200 for t in gates),
            offers=offers,
            scans=8 * offers,
            examples=c["examples"],
            private=c["private"],
            cpu=round(spend(k, arm, i=i), 6),
            database=c["cycle"][i - 1][3] if i else c["start"],
            peak=max(r[1] for r in c["init"] + c["cycle"][:i]),
            pin=r["pin"],
            private_CE=r["loss"] / 1e12,
            private_mass=r["share"] / 1e12,
            sealed_CE=mean(prediction[name][1]),
            sealed_mass=mean(prediction[name][0]),
            accuracy=mean(accuracy),
            guarantees=len(now),
            retained=len(now & original),
            missing=len(original - now),
            loss=len(lost),
            recovery=len(recovered),
            first=len(first),
            net=len(now) - len(prev),
            uct=mean(paid[name]) if name in paid else "",
        )
        seen = seen | now
        prev = now


def tables():
    lock()
    rows = []
    allm = []
    for k in range(12):
        p, q, x = pred(k), check(k), play(k)
        assert q["A.0"] == q["P.0"] and q["B.0"] == q["C.0"]
        allm.append(
            dict(
                share={m: d[0] for m, d in p.items()},
                CE={m: d[1] for m, d in p.items()},
                exact={m: d[0] for m, d in q.items()},
                wins={m: d[1] for m, d in q.items()},
                uct=x,
            )
        )
        for arm in ARMS:
            rows.extend(trace(k, arm, p, q, x))
    f = io.StringIO()
    writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    freeze(out / "trajectory.csv", f.getvalue())
    comparisons = {}
    pairs = [
        (f"{a}.{i}", f"{b}.{i}")
        for i in [2, 10]
        for a, b in [
            ("P", "A"),
            ("P", "random"),
            ("P", "single"),
            ("P", "S"),
            ("B", "A"),
            ("C", "B"),
            ("C", "P"),
            ("D", "ungated"),
            ("safe", "D"),
            ("D", "B"),
            ("D", "optim"),
            ("D", "C"),
            ("S", "A"),
            ("single", "A"),
        ]
    ]
    pairs += [
        (
            f"{m}.10",
            "B.0" if m in ["B", "C", "D", "safe", "ungated", "optim"] else "A.0",
        )
        for m in ARMS
    ]
    pairs += [(m + ".10", m + "-" + t) for m in ["D", "safe"] for t in ["all", "later"]]
    pairs += [
        (f"{a}@{n}", f"{b}@{n}")
        for n in (4, 12)
        for a, b in [("P", "A"), ("C", "B"), ("P", "S")]
    ]
    pairs += [
        ("B.0", "A.0"),
        ("P.2", "A.0"),
        ("A.2", "A.0"),
        ("S.2", "A.0"),
        ("D.10", "A.0"),
    ]
    for a, b in pairs:
        c = {}
        for metric, data in allm[0].items():
            if a in data and b in data:
                c[metric] = contrast(
                    *[[r[metric][m] for r in allm] for m in (a, b)],
                    1 if metric == "CE" else 100,
                    metric in ("wins", "exact", "uct"),
                )
        comparisons[a + "-" + b] = c
    put(out / "comparisons.json.gz", comparisons)
    if not (out / "assessment-costs.json").exists():
        put(
            out / "assessment-costs.json",
            {
                f"{t}-{k}": read(w / f"{t}-{k}.cost")
                for k in range(12)
                for t in ["games", "proof", "pred"]
            },
        )
    for arm in ARMS:
        last = [r for r in rows if r["arm"] == arm and r["cycle"] == 10]
        print(
            arm,
            *[
                round(mean(r[key] for r in last), 5)
                for key in [
                    "accepts",
                    "sealed_mass",
                    "sealed_CE",
                    "accuracy",
                    "guarantees",
                    "retained",
                    "missing",
                    "uct",
                    "cpu",
                    "gates",
                    "new_parents",
                ]
            ],
        )
    for pair in [
        "P.2-A.2",
        "C.2-B.2",
        "P.10-A.10",
        "B.0-A.0",
        "P.2-S.2",
        "P.10-S.10",
        "D.10-A.0",
        "P.10-A.0",
        "P.2-A.0",
        "S.10-A.0",
        "single.2-A.2",
        "D.10-D-all",
    ]:
        print(
            pair,
            " ".join(
                m
                + str(
                    [
                        [round(n, 5 if m == "CE" else 2) for n in x["histories"]]
                        for x in rows
                    ]
                )
                for m, rows in comparisons[pair].items()
                if m in ["uct", "CE", "share"]
            ),
        )


if __name__ == "__main__":
    costs = load("costs.json.gz")
    tables()
