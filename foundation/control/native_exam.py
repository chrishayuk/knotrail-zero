"""Frozen trials. Predictions are computed on all 16 possible inputs before evaluation."""

from teach import g, out, panel, extra
from control_metrics import frozen
from paired import seal, teaching, queries
from authority import context, decide
from permission_scores import stats
from statistics import mean
from collections import Counter
from itertools import combinations
import sys


def verify(m, suffix):
    # Independent audit only. Never used to construct an execution table.
    k = m["producer"]
    rows = teaching(k, suffix, m["n"])
    assert g.digest(rows) == m["source"]
    fit = m["fit"]
    groups = {r["group"] for r in rows}
    assert groups.isdisjoint({r for r, _ in g.load(out / f"panel{k}.gz")})
    assert len(groups) == fit["groups"]
    projections = (
        [list(p) for d in range(3) for p in combinations(range(4), d)]
        if m["mode"] == "context"
        else [[]]
    )
    assert [s["keys"] for s in fit["scores"]] == projections
    for score in fit["scores"]:

        def cell(r):
            return tuple(r["attrs"][j] for j in score["keys"])

        total = Counter()
        held = Counter()
        for r in rows:
            total[cell(r)] += r["gain"]
            held[r["group"], cell(r)] += r["gain"]
        acted = [r for r in rows if total[cell(r)] > held[r["group"], cell(r)]]
        assert (
            len(total) == score["cells"]
            and len(acted) == score["invoked"]
            and sum(r["gain"] for r in acted) == score["gain"]
        )
    best = max((s["gain"], -len(s["keys"])) for s in fit["scores"])
    assert fit["selected"] == [
        s["keys"] for s in fit["scores"] if (s["gain"], -len(s["keys"])) == best
    ]
    for a, q, grant in zip(m["answers"], queries(k, suffix), m["grant"], strict=True):
        permit = []
        for v in a["votes"]:
            keys = v["keys"]
            gains = [
                r["gain"]
                for r in rows
                if all(r["attrs"][j] == q["attrs"][j] for j in keys)
            ]
            ans = v["offers"][0]["estimate"]
            assert (ans is None and not gains) or (
                gains and len(gains) == ans[1] and abs(mean(gains) - ans[0]) < 1e-12
            )
            permit.append(sum(gains) > 0)
        assert len(permit) == len(fit["selected"]) and int(all(permit)) == grant


def policies():
    assert seal() == g.load(out / "native-seal.json")
    result = []
    ref = g.load(out / "crossed.gz")["fits"]
    for k, h in enumerate(frozen()["histories"]):
        suffix = h["tables"]["learn_deployment"][1:]
        gates = {}
        for n in [1, 5]:
            for mode in ["context", "pooled"]:
                m = g.load(out / f"native-{n}-{k}-{mode}.gz")
                assert (n, k, mode) == (m["n"], m["producer"], m["mode"])
                verify(m, suffix)
                gates[f"{mode}{n}"] = m["grant"]
        gates["encoded"] = [
            int(v > 0)
            for v in next(
                r["gate"]["decision"]
                for r in ref
                if r["suffix"] == k and r["first"] == (k + 1) % 6
            )
        ]
        result.append((suffix, gates))
    return result


def check(rows, ids, models):
    keys = ["context1", "pooled1", "context5", "pooled5", "encoded", "reject", "once"]
    series = {k: [] for k in keys}
    counts = {k: Counter() for k in keys}
    producer = {k: [[] for _ in models] for k in keys}
    for root, pairs in rows:
        sums = {k: [] for k in keys}
        for j, (steps, gates) in enumerate(models):
            credits = Counter()
            for i in ids:
                for s in pairs[i]:
                    v = s[0][1]
                    if len(s) > 1:
                        b = s[1 + decide(s[1:], steps)][1]
                        bits = {k: values[context(s[0])] for k, values in gates.items()}
                    else:
                        b = v
                        bits = {k: 0 for k in gates}
                    bits.update(reject=0, once=int(len(s) > 1))
                    for k, on in bits.items():
                        z = (s[1][1] if k == "once" else b) if on else v
                        credits[k] += (z + 1) / 2
                        c = counts[k]
                        c["games"] += 1
                        c["opportunities"] += len(s) > 1
                        c["grants"] += on
                        c["lost"] += v == 1 and z < 1
                        c["new"] += v < 1 and z == 1
            for k in keys:
                point = credits[k] / (2 * len(ids))
                producer[k][j].append(point)
                sums[k].append(point)
        for k in keys:
            series[k].append(mean(sums[k]))
    contrasts = {}
    for a, b in [
        ("context1", "pooled1"),
        ("context5", "pooled5"),
        ("context1", "reject"),
        ("context1", "once"),
        ("context1", "encoded"),
    ]:
        contrasts[a + "-" + b] = stats([x - y for x, y in zip(series[a], series[b])])
    return dict(
        arms={
            k: dict(
                score=stats(series[k]),
                history=[100 * mean(h) for h in producer[k]],
                **counts[k],
            )
            for k in keys
        },
        paired=contrasts,
    )


if __name__ == "__main__":
    models = policies()
    print("independent audit passed", flush=True)
    if "--offline" not in sys.argv:
        extra(True, True)
        for k in (11, 12):
            panel(k)
    a, b = [g.load(out / f"panel{k}.gz") for k in (11, 12)]
    result = dict(worker=seal(), evaluation=g.digest(a + b))
    for label, ids in [("source", range(12)), ("transfer", range(12, 18))]:
        result[label] = [check(r, ids, models) for r in (a, b, a + b)]
        print(label, result[label][-1]["paired"])
    g.write(out / "native-results.json", result)
