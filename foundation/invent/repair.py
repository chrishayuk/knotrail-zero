"""Opening replication of the single case and independent fit replication."""

from summary import pair, mean, sqrt, stdev, load, out, json


def interval(v):
    x = mean(v)
    h = {512: 1.965, 12: 2.201}[len(v)] * stdev(v) / sqrt(len(v))
    return [round(z, 5) for z in [x, x - h, x + h]]


def compute():
    rows = [r for j in range(12) for r in load(out / f"rep{j:02}.gz")]
    refs = load(out / "rep-index.json")
    points = [[pair(t) for t in row["results"]] for row in rows[:512]]
    sets = [
        {i for i, r in enumerate(rows[512:]) if r["results"][p][1]}
        for p in range(len(points[0]))
    ]
    scores = {arm: [[r[a[arm]] for r in points] for a in refs] for arm in refs[0]}
    scores["random"] = [
        [mean(scores["fixed" + str(k)][h][j] for k in range(5)) for j in range(512)]
        for h in range(13)
    ]
    report = {}
    for arm, m in scores.items():

        def contrast(ref):
            v = [[i - j for i, j in zip(xx, yy)] for xx, yy in zip(m, scores[ref])]
            d = list(map(mean, zip(*v[1:])))
            return dict(
                original=interval(v[0]),
                openings=interval(d),
                fits=interval(list(map(mean, v[1:]))),
                halves=[mean(d[:256]), mean(d[256:])],
            )

        data = dict(
            original=mean(m[0]),
            score=mean(map(mean, m[1:])),
            fits=list(map(mean, m[1:])),
            vs={k: contrast(k) for k in ("before", "revert", "A", "apply", "random")},
        )
        if arm != "random":
            data["guarantees"] = [
                dict(
                    count=len(sets[a[arm]]),
                    gained=sorted(sets[a[arm]] - sets[a["before"]]),
                    lost=sorted(sets[a["before"]] - sets[a[arm]]),
                    extra=sorted(sets[a[arm]] - sets[a["A"]]),
                    missing=sorted(sets[a["A"]] - sets[a[arm]]),
                )
                for a in refs
            ]
        report[arm] = data
    assert report["A"]["score"] == 50
    return report


if __name__ == "__main__":
    report = compute()
    p = out / "repair.json"
    data = json.dumps(report, separators=(",", ":"), sort_keys=True)
    if p.exists():
        assert p.read_text() == data
    else:
        p.write_text(data)
    for k, d in report.items():
        print(
            k,
            d["original"],
            round(d["score"], 3),
            [
                (a["count"], len(a["gained"]), len(a["lost"]), len(a["extra"]))
                for a in d.get("guarantees", [])
                if a["gained"] or a["lost"]
            ][:4],
        )
    print(report["all"]["vs"])
