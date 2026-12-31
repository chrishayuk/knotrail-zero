"""Predeclared estimands by controller and opening. Analytic matched-rate controls."""

from origins import (
    g,
    out,
    depths,
    arms,
    generate,
    training,
    screening,
    exams,
    fetch,
)
from prospect import chain, games, qualification, gain
from acquisition import freeze
from authority import decide
from permission_scores import stats
from statistics import mean, stdev
from math import sqrt
from collections import Counter


def cost(model, depth, arm):
    nodes = model["nodes"]
    seen = set()

    def visit(k):
        if k in seen:
            return
        seen.add(k)
        n = nodes[k]
        for p in n["origin"]:
            for j in p["labels"]:
                visit(j)
        for j in n["execute"]:
            visit(j)

    ids = model["paths"][str(depth)][arm]
    visit(ids[0])
    unique = set()
    active = set()
    total = Counter()
    for i in sorted(seen):
        node = nodes[i]
        total["rows"] += node["rows"]
        total["cpu"] += node["cpu"]
        total["core_bytes"] += node["bytes"]
        total["scored"] += len((node["model"] or {}).get("scores", [])) * node["rows"]
        total["fits"] += node["model"] is not None
        active.update(node["direct"])
        for p in node["origin"]:
            unique.update(p["groups"])
    deployed = [nodes[k] for k in ids]
    total["available"] = len(unique)
    total["observed"] = len(active)
    total["qualification"] = 32 if arm == "prospective" else 0
    total["lifetime"] = total["qualification"] + len(unique)
    total["direct"] = sum(len(p["direct_overlap"]) for p in deployed[0]["origin"])
    total["indirect"] = sum(len(p["indirect_only"]) for p in deployed[0]["origin"])
    total["groups"] = len(deployed[0]["direct"])
    return dict(total)


def trial(s, path):
    j = decide(s, path)
    z = s[0][1]
    b = s[j][1]
    f = 1 + decide(s[1:], path[1:]) if len(s) > 1 else 0
    return (
        (s[f][1] - z) / 2,
        (b - z) / 2,
        int(j > 0),
        int(z == 1 and b < 1),
        int(z < 1 and b == 1),
        j,
    )


def matched(panel, paths):
    # Compute random grant expectation per source policy, holding each suffix fixed.
    sums = {a: Counter() for a in arms}
    for i in range(12):
        cases = [s for _, p in panel for s in p[i]]
        eligible = [s for s in cases if len(s) > 1]
        if not eligible:
            continue
        values = {}
        for a, path in paths.items():
            if path is None:
                continue
            v = [trial(s, path) for s in eligible]
            k = sum(r[2] for r in v)
            values[a] = (k, sum(r[1] for r in v), mean(r[0] for r in v))
        smallest = min([k for k, _, _ in values.values() if k] + [len(cases)])
        for a, (k, actual, forced) in values.items():
            if a in ("direct", "ancestral"):
                limit = min(values["direct"][0], values["ancestral"][0])
                if limit:
                    sums[a]["pair_gain"] += limit * actual / k
                    sums[a]["pair_random"] += limit * forced
                    sums[a]["pair_rate"] += limit
            if k:
                sums[a]["random"] += k * forced
                sums[a]["common"] += smallest * actual / k
                sums[a]["common_random"] += smallest * forced
                sums[a]["common_rate"] += smallest
                sums[a]["active"] += 1
    for a in arms:
        sums[a] = {
            k: 100 * sums[a][k] / (24 * len(panel))
            for k in [
                "random",
                "common",
                "common_random",
                "common_rate",
                "pair_gain",
                "pair_random",
                "pair_rate",
            ]
        } | dict(active=sums[a]["active"])
    return sums


def evaluate():
    a, b = fetch("x0"), fetch("x1")
    q = g.load(out / "qualified.json")
    output = {}
    for d in depths:
        histories = []
        for h in range(6):
            model = fetch(f"model{h}")
            private = q["histories"][h]["records"][str(d)]
            paths = {m: chain(model, d, m) for m in arms}
            if not private["accepted"]:
                paths["prospective"] = None
            rows = {}
            for m, path in paths.items():
                original = chain(model, d, m)
                first = original[0]
                teach = fetch(f"h{h}b0")
                force, whole = gain(teach, original)
                estimate = 100 * first["margin"] / (len(teach) * 24)
                if m != "cross":
                    assert abs(estimate - force) < 1e-10
                # Cross-fitted estimate replays each example against its own held-out suffix.
                if m == "cross":
                    whole = (
                        50
                        * sum(
                            sum((j - 2) * v for j, v in enumerate(row))
                            for i, row in enumerate(first["support"])
                            if first["decision"][i]
                        )
                        / (len(teach) * 24)
                    )
                if m == "prospective":
                    estimate, whole = private["before"]
                c = cost(model, d, m)
                entry = dict(
                    cost=c,
                    estimate=estimate,
                    train=whole,
                    admitted=bool(path),
                    pin=first["scope"],
                )
                if m == "direct" and d >= 4:
                    entry["shadow"] = gain(fetch(f"h{h}b2"), original)[0]
                # The prospective diagnostic always assesses the pre-screen model as well.
                if m == "prospective":
                    entry["unfiltered"] = gain(a + b, original)
                values = []
                for row in a + b:
                    xx = [
                        trial(s, path) if path else (0, 0, 0, 0, 0, 0)
                        for s in games([row])
                    ]
                    values.append([sum(v) / 24 for v in zip(*xx)])
                entry["means"] = [mean(x) for x in zip(*values)]
                entry["openings"] = values
                realised = entry.get(
                    "unfiltered", [100 * z for z in entry["means"][:2]]
                )
                entry["optimism"] = estimate - realised[0]
                entry["whole_optimism"] = whole - realised[1]
                rows[m] = entry
            for m, r in matched(a + b, paths).items():
                rows[m]["rate"] = r
            histories.append(rows)
        output[str(d)] = histories
    return output


def summary(data):
    prior_win = mean(s[0][1] == 1 for s in games(fetch("x0") + fetch("x1")))
    result = {}
    for d, hs in data.items():
        summary = {}
        for m in arms:
            items = [h[m] for h in hs]
            calls = [
                list(map(mean, zip(*row)))
                for row in zip(*(e["openings"] for e in items))
            ]
            force, score, permitted, lost, won, uses = zip(*calls)
            summary[m] = dict(
                estimate=mean(e["estimate"] for e in items),
                optimism=mean(e["optimism"] for e in items),
                whole_optimism=mean(e["whole_optimism"] for e in items),
                forced=mean(
                    e.get("unfiltered", [100 * e["means"][0]])[0] for e in items
                ),
                score=stats([s + 0.5 for s in score]),
                grants=stats(permitted),
                lost=100 * mean(lost) / prior_win,
                new=100 * mean(won),
                uses=mean(uses),
                admitted=sum(e["admitted"] for e in items),
                by_history=[50 + 100 * e["means"][1] for e in items],
                cost={k: mean(e["cost"][k] for e in items) for k in items[0]["cost"]},
                rate={k: mean(e["rate"][k] for e in items) for k in items[0]["rate"]},
            )
        deltas = [h["direct"]["optimism"] - h["ancestral"]["optimism"] for h in hs]
        se = 2.570582 * stdev(deltas) / sqrt(6)
        split = []
        for i in range(2):
            split.append(
                mean(
                    h["direct"]["estimate"]
                    - h["ancestral"]["estimate"]
                    - 100
                    * mean(
                        x[0] - y[0]
                        for x, y in zip(
                            h["direct"]["openings"][128 * i : 128 * i + 128],
                            h["ancestral"]["openings"][128 * i : 128 * i + 128],
                        )
                    )
                    for h in hs
                )
            )
        summary["primary"] = dict(
            deltas=deltas,
            panels=split,
            interval=[mean(deltas), mean(deltas) - se, mean(deltas) + se],
        )
        if int(d) >= 4:
            summary["primary"]["shadow"] = [
                h["direct"]["estimate"] - h["direct"]["shadow"] for h in hs
            ]
        result[d] = summary
    return result


if __name__ == "__main__":
    assert freeze() == g.load(out / "freeze.json")
    assert qualification() == g.load(out / "qualified.json")
    generate(exams(), training() + screening())
    data = evaluate()
    g.write(out / "effects.gz", data)
    r = summary(data)
    g.write(out / "summary.json", r)
    print(r["8"]["primary"])
