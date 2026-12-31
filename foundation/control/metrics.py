"""Score all policies on identical starts. Keep training histories distinct from outcomes."""

from authority import g, out, targets, methods, context, decide
from permission_scores import stats
from statistics import mean
from collections import Counter


def frozen():
    models = g.load(out / "controllers.gz")
    assert models["sources"] == g.load(out / "pin.json")
    assert g.load(out / "freeze.json") == dict(
        pin=g.digest(models), source=g.digest(models["sources"])
    )
    return models


def assess(rows, models, ids):
    n = len(models["histories"])
    cases = [[s for i in ids for s in pairs[i]] for _, pairs in rows]
    series = {}
    result = {}

    def measure(name, fn, histories):
        scores = []
        counts = Counter()
        for h in histories:
            per = []
            for games in cases:
                total = 0
                for seq in games:
                    k = fn(h, seq)
                    z = seq[k][1]
                    delta = z - seq[0][1]
                    total += z + 1
                    counts["better"] += delta > 0
                    counts["worse"] += delta < 0
                    counts["uses"] += k
                    counts["games"] += 1
                per.append(total / (2 * len(games)))
            scores.append(per)
        v = list(map(mean, zip(*scores)))
        series[name] = v
        result[name] = dict(
            score=stats(v),
            by_history=[round(100 * mean(p), 4) for p in scores],
            **counts,
        )

    for name, cap in [("reject", 0), ("once", 1), ("three", 3), ("repeat", 25)]:
        measure(name, lambda h, s: min(cap, len(s) - 1), [0])
    for m in methods:
        for t in targets:
            label = m + "_" + t
            tables = [h["tables"][label] for h in models["histories"]]
            for suffix, cap in [("one", 1), ("full", 25)]:
                measure(
                    label + "_" + suffix,
                    lambda h, s: decide(s, tables[h], cap),
                    range(n),
                )

    def diff(a, b):
        return [x - y for x, y in zip(series[a], series[b])]

    contrasts = {}
    for m in methods:
        full, one = [
            diff(m + "_deployment_" + c, m + "_isolated_" + c) for c in ["full", "one"]
        ]
        contrasts[m] = dict(
            full=stats(full),
            one=stats(one),
            interaction=stats([x - y for x, y in zip(full, one)]),
        )
    for baseline in (
        "once",
        "reject",
        "cell_deployment_full",
        "pooled_deployment_full",
    ):
        contrasts["vs_" + baseline] = stats(diff("learn_deployment_full", baseline))
    audits = {}
    for target in targets:
        cnt = Counter()
        for h in models["histories"]:
            table = h["tables"]["learn_" + target]
            for games in cases:
                for s in games:
                    for j, row in enumerate(s[:-1]):
                        cnt["consulted"] += 1
                        if j >= len(table):
                            cnt["untrained_depth"] += 1
                            break
                        i = context(row)
                        r = table[j]
                        decision = r["decision"][i]
                        status = (
                            "unobserved"
                            if not sum(r["evidence"][i])
                            else "tied"
                            if not sum(
                                (a - 2) * v for a, v in enumerate(r["evidence"][i])
                            )
                            else "labelled"
                        )
                        cnt[status] += 1
                        if decision != 1:
                            cnt["abstained" if decision == 0 else "denied"] += 1
                            break
                        cnt[status + "_grants"] += 1
                        k = 1 + decide(s[j + 1 :], table[j + 1 :])
                        z = s[j + k][1] - s[j][1]
                        cnt[status + "_increment"] += z
        audits[target] = dict(cnt)
    return dict(arms=result, contrasts=contrasts, coverage=audits, openings=len(rows))


def screen(rows, models):
    metrics = assess(rows, models, range(12))
    ok = all(metrics["contrasts"]["vs_" + k][1] > 0 for k in ("once", "reject"))
    return dict(
        models=g.digest(models),
        panel=g.digest(rows),
        assessment=metrics,
        qualified=ok,
        promote=False,
    )


def report(a, b, models):
    parts = {}
    for family, ids in [("source", range(12)), ("transfer", range(12, 18))]:
        tests = [assess(x, models, ids) for x in (a, b, a + b)]
        effects = [z["contrasts"]["learn"]["full"] for z in tests]
        parts[family] = dict(
            panels=tests,
            passed=all(e[0] > 0 for e in effects[:2]) and effects[2][1] > 0,
        )
    return dict(pins=[g.digest(v) for v in (a, b, models)], **parts)
