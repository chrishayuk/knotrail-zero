"""Opening and fit uncertainty are separate. Means are over complete policy opportunities."""

from audit import out, panel, read, json
from statistics import mean, stdev
from math import sqrt


def ci(values):
    n = len(values)
    m = mean(values)
    t = {6: 2.571, 256: 1.970, 512: 1.965, 1024: 1.962}[n]
    w = t * stdev(values) / sqrt(n)
    return [round(v, 5) for v in (m, m - w, m + w)]


def contrast(xx, yy):
    v = [
        [x - y for x, y in zip(xs, ys, strict=True)]
        for xs, ys in zip(xx, yy, strict=True)
    ]
    d = list(map(mean, zip(*v)))
    return dict(
        roots=ci(d),
        fits=ci(list(map(mean, v))),
        halves=[mean(d[: len(d) // 2]), mean(d[len(d) // 2 :])],
    )


def summary(scores):
    base = scores["A"]

    def metrics(v):
        return dict(
            fits=list(map(mean, v)),
            score=ci(list(map(mean, zip(*v)))),
            vsA=contrast(v, base),
        )

    stats = {k: metrics(v) for k, v in scores.items()}
    return dict(
        arms=stats, primary={k: contrast(scores["main"], v) for k, v in scores.items()}
    )


def games(name, aliases):
    rows = panel(name, 0) + panel(name, 1)

    def score(x, h, k):
        return x["refs"][k][1] if k in x["refs"] else x["players"][aliases[h][k]][1]

    scores = {
        k: [
            [50 + 25 * sum(score(r, h, k) for r in pair) for pair in rows]
            for h in range(6)
        ]
        for k in [*aliases[0], *rows[0][0]["refs"]]
    }
    if name != "new-uct":
        assert all(x == 50 for row in scores["A"] for x in row)
    return summary(scores)


def sets(rows):
    ids = set(range(len(rows)))
    refs = {
        k: {i for i, r in enumerate(rows) if r["refs"][k][1]} for k in rows[0]["refs"]
    }
    exact, ab, abc = [{i for i, r in enumerate(rows) if r["ceil"][j]} for j in range(3)]
    wide = set.union(*refs.values())
    d = dict(
        pair=refs["A"] | refs["B"],
        wide=wide,
        perfect=exact,
        ab=ab,
        abc=abc,
        still=exact - wide,
        impossible=ids - exact,
    )
    return refs, d


def changes(x, y):
    return dict(gained=sorted(x - y), lost=sorted(y - x), retained=len(x & y))


def endgames(name, aliases):
    rows = panel(name, 0) + panel(name, 1)
    refs, d = sets(rows)
    wins = {
        k: [{i for i, r in enumerate(rows) if r["players"][a[k]][1]} for a in aliases]
        for k in aliases[0]
    }
    scores = {
        k: [[100 * int(i in w) for i in range(len(rows))] for w in ws]
        for k, ws in {**wins, **{k: [v] * 6 for k, v in refs.items()}}.items()
    }
    report = summary(scores)
    report.update(predecessors={k: sorted(v) for k, v in {**refs, **d}.items()})
    report["cases"] = []
    for h in range(6):
        w = {k: v[h] for k, v in wins.items()}
        m = w["main"]
        assert w["restricted"] <= d["ab"]
        tests = dict(
            outsidePair=m - d["pair"],
            outsideWide=m - d["wide"],
            outsideABC=m - d["abc"],
            outsideAB=m - d["ab"],
            beyondControls=m
            - d["wide"]
            - w["linear"]
            - w["random"]
            - w["fixed"]
            - w["scratch"]
            - w["sham"],
            needsBoth=m - w["early"] - w["child"],
            needsTraining=m - w["freshChild"],
            trainingLoss=w["freshChild"] - m,
            strict=m - w["early"] - w["child"] - w["freshChild"] - d["abc"],
            triple=m
            - w["noFirst"]
            - w["noMiddle"]
            - w["early"]
            - w["freshChild"]
            - d["abc"],
        )
        report["cases"].append(
            dict(
                wins={k: sorted(v) for k, v in w.items()},
                vsA=changes(m, refs["A"]),
                stages=[
                    changes(w[k], w[b] if b else refs["A"])
                    for k, b in [("first", None), ("early", "first"), ("main", "early")]
                ],
                **{k: sorted(v) for k, v in tests.items()}
            )
        )
    return report


def archive():
    rows = [r for j in range(3) for r in panel("old", j)]
    r, d = sets(rows)
    old = r["retain"] - d["pair"]
    assert len(old) == 24
    winners = [{i for i, t in enumerate(rows) if t["players"][k][1]} for k in range(6)]
    return dict(
        references={k: len(v) for k, v in {**r, **d}.items()},
        targets=sorted(old),
        recovered=[sorted(v & old) for v in winners],
        older=[
            sorted(v - d["wide"] - {i for i, q in enumerate(rows) if q["older"]})
            for v in winners
        ],
        outside=[sorted(v - d["abc"]) for v in winners],
        wins=[len(v) for v in winners],
    )


def study():
    report = {"historical": archive()}
    for tag, path in [("", "index.json"), ("new-", "confirm-index.json")]:
        aliases = read(path)["aliases"]
        report[tag + "ends"] = endgames(tag + "ends", aliases)
        report[tag + "starts"] = games(tag + "starts", aliases)
        if tag:
            report["new-uct"] = games("new-uct", aliases)
    return report


if __name__ == "__main__":
    r = study()
    data = json.dumps(r, sort_keys=True, separators=(",", ":"))
    path = out / "metrics.json"
    if path.exists():
        assert path.read_text() == data
    else:
        path.write_text(data)
    for k, v in r.items():
        if k == "historical":
            continue
        print(
            k,
            "scores",
            [
                (a, round(v["arms"][a]["score"][0], 2))
                for a in (
                    "A",
                    "main",
                    "scratch",
                    "linear",
                    "restricted",
                    "early",
                    "child",
                    "random",
                    "fixed",
                )
            ],
        )
        print("vs A", v["primary"]["A"])
        if k.endswith("ends"):
            print("counts", {name: len(ids) for name, ids in v["predecessors"].items()})
            print("vs freshChild", v["primary"]["freshChild"])
            for key in (
                "outsideABC",
                "outsideWide",
                "needsBoth",
                "strict",
                "triple",
                "beyondControls",
            ):
                print(key, [len(c[key]) for c in v["cases"]])
            print(
                "gains/losses",
                [(len(c["vsA"]["gained"]), len(c["vsA"]["lost"])) for c in v["cases"]],
            )
