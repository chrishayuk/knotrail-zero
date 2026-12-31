"""Match suffix, evidence budget and every position. Change who generated the continuation."""

from teach import g, out, extra, panel
from authority import learn, context, decide
from control_metrics import frozen
from permission_scores import stats
from statistics import mean
from collections import Counter
import sys


def cross(worker):
    models = frozen()
    fits = []
    for h in range(6):
        seqs = [s for _, p in g.load(out / f"panel{h}.gz") for pair in p for s in pair]
        for k, fit in enumerate(models["histories"]):
            table = fit["tables"]["learn_deployment"]
            cells = [[] for _ in range(16)]
            for s in seqs:
                if len(s) < 2:
                    continue
                v = s[1 + decide(s[1:], table[1:])][1] - s[0][1]
                cells[context(s[0])].append(v)
            first = learn(cells, "learn", worker)
            if k == h:
                assert first == table[0]
            fits.append(
                dict(
                    first=h,
                    suffix=k,
                    gate=first,
                    margin=50 * sum(map(sum, cells)) / len(seqs),
                )
            )
    return dict(fits=fits, models=g.digest(models))


def score(rows, crossed, ids):
    models = frozen()
    assert crossed["models"] == g.digest(models)
    group = []
    for r in crossed["fits"]:
        t = models["histories"][r["suffix"]]["tables"]["learn_deployment"]
        group.append((r["first"] == r["suffix"], [r["gate"]] + t[1:]))
    per = []
    for root, ps in rows:
        values = []
        for i in ids:
            for s in ps[i]:
                a = s[0][1]
                z = s[min(1, len(s) - 1)][1]
                totals = [[0] * 4 for _ in range(2)]
                for same, table in group:
                    j = decide(s, table)
                    b = s[j][1]
                    r = totals[int(same)]
                    r[0] += int(j > 0)
                    r[1] += (b + 1) / 2
                    r[2] += int(b > a)
                    r[3] += int(b < a)
                f, x, u, v = [n / 30 for n in totals[0]]
                b, y, j, k = [n / 6 for n in totals[1]]
                values.append(
                    [b, f, b - f, y, x, x - y, (z + 1) / 2, x - (z + 1) / 2, j, k, u, v]
                )
        per.append(list(map(mean, zip(*values))))
    return dict(
        zip(
            "reuse_grant distinct_grant grant_diff reuse_score distinct_score score_diff once distinct_vs_once reuse_gain reuse_loss distinct_gain distinct_loss".split(),
            map(stats, zip(*per)),
        )
    )


def challenge(rows):
    c = Counter()
    for root, p in rows:
        for s in p[5]:
            if len(s) > 1 and context(s[0]) in (3, 11):
                i = context(s[0])
                x = s[1][1] - s[0][1]
                c[str(i) + ("_good" if x > 0 else "_bad" if x < 0 else "_neutral")] += 1
    return dict(c)


def results(rows, crossed):
    d = dict(record=g.digest(rows), policies=g.digest(crossed))
    for name, ids in [("source", range(12)), ("transfer", range(12, 18))]:
        d[name] = [score(p, crossed, ids) for p in [*rows, rows[0] + rows[1]]]
    d["distinction"] = [challenge(p) for p in rows]
    return d


if __name__ == "__main__":
    from foundation.control.fit import worker

    if "--offline" not in sys.argv:
        x = cross(worker)
        g.write(out / "crossed.gz", x)
        g.write(out / "cross-pin.json", g.digest(x))
        print("sealed", g.digest(x), flush=True)
        extra(True)
        for k in (9, 10):
            panel(k)
    x = g.load(out / "crossed.gz")
    assert g.digest(x) == g.load(out / "cross-pin.json")
    rows = [g.load(out / f"panel{k}.gz") for k in [9, 10]]
    d = results(rows, x)
    g.write(out / "reuse.json", d)
    print(d["source"][-1], d["distinction"])
