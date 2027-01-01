"""Paired intervention audit. All grants made without access to opponent continuations."""

from games import g, out, panel
from policy import (
    events,
    indices,
    criteria,
    decision,
    public,
    exposed,
    seal,
    uniform,
    predict,
    pairs,
)
from collections import defaultdict, Counter
from itertools import product
import sys
import numpy as np


def assess_inputs(games, inputs, fresh):
    if fresh:
        grants = []
        for h in range(6):
            model = g.load(out / f"learner{h}.json")
            parent = model["parent"]
            go = {
                k: predict(model[k], parent, inputs)
                for k in ("order", "context", "pool", "direct")
            }
            assert all(v == model["nomination"] for v in go["order"])
            grants.append(go)
        g.write(out / "grants.gz", grants)
    return g.load(out / "grants.gz")


def menu(e, z, order, learned, pooled, grant):
    first = indices(e, order[0])
    A, B = [[len(s) // 2 - 2 for s, v in a["probe"]] for a in z[4]]

    def cost(index):
        return A[index[0]] + B[index[1]]

    def evaluate(u, v=None):
        value, tie = decision(e, u, v)
        return value, float(tie), cost(u) + (cost(v) if v else 0)

    def follow(q):
        return evaluate(first, indices(e, q, first))

    R = {k: follow(k) for k in criteria}
    tests = {
        k + k: evaluate(indices(e, k), indices(e, k, indices(e, k))) for k in criteria
    }
    other = [
        (i, j)
        for i, j in product(range(4), repeat=2)
        if i != first[0] and j != first[1]
    ]
    random_next = [evaluate(first, ij) for ij in other]
    random_both = [
        evaluate((a, c), (b, d)) for (a, b), (c, d) in product(pairs, repeat=2)
    ]
    tests.update(
        fixed=R[order[1]],
        learned=R[learned or order[1]],
        pooled=R[pooled or order[1]],
        single=evaluate(first),
        direct=(float(bool(grant)), 0.0, 0.0),
        uniform=np.mean(random_both, 0),
        random_next=np.mean(random_next, 0),
        **{"next_" + k: v for k, v in R.items()},
    )
    assert abs(tests["uniform"][0] - uniform(e)) < 1e-12
    for k, rows in [("any", random_both), ("suffix", random_next)]:
        for op, f in [("max", max), ("min", min)]:
            tests[k + op] = (f(a for a, _, _ in rows), 0.0, 0.0)
    return tests


def bounds(a):
    x = np.array(a)
    assert x.shape == (6, 32)

    def interval(d, c):
        m = d.mean()
        width = c * d.std(ddof=1) / np.sqrt(len(d))
        return list(map(float, (m, m - width, m + width)))

    return dict(
        batches=interval(x.mean(0), 2.039513),
        histories=interval(x.mean(1), 2.570582),
        opponents=x.reshape(6, 2, 16).mean((0, 2)).tolist(),
        panels=x.reshape(6, 4, 8).mean((0, 2)).tolist(),
        fits=x.mean(1).tolist(),
    )


def score(games, grants, inputs, suffix):
    rows = list(events(games))
    j = np.array([idx // 16 for idx, r, s, z in rows])
    a, b = np.array([[arm["test"][suffix][1] for arm in z[4]] for *_, z in rows]).T
    dy = (b - a) / 2
    original = np.array(
        [
            z[1] if len(z) == 2 else z[4][0]["test"][suffix][1]
            for r, seed, ss in games
            for z in ss
        ]
    )
    baseline = 50 * (1 + original.reshape(32, 32).mean(1))
    wins = int((original == 1).sum())

    def blocks(v):
        return np.bincount(j, weights=v, minlength=32) * 100 / 32

    def avg(arr):
        return float(np.mean(arr))

    models = []
    authority = []
    for h, go in enumerate(grants):
        order = g.load(out / f"learner{h}.json")["parent"]["fixed"]
        decisions = defaultdict(list)
        for i, (_, r, seat, z) in enumerate(rows):
            for name, value in menu(
                inputs[i],
                z,
                order,
                go["context"][i][0],
                go["pool"][i][0],
                go["direct"][i][0],
            ).items():
                decisions[name].append(value)
        tests = {k: np.array(v).T for k, v in decisions.items()}
        tests["suffix_hindsight"] = np.array(
            [
                np.where(dy > 0, tests["suffixmax"][0], tests["suffixmin"][0]),
                np.zeros(len(rows)),
                np.zeros(len(rows)),
            ]
        )
        tests["all_hindsight"] = np.array(
            [
                np.where(dy > 0, tests["anymax"][0], tests["anymin"][0]),
                np.zeros(len(rows)),
                np.zeros(len(rows)),
            ]
        )
        fit = {}
        for name, (v, tie, cost) in tests.items():
            if name.endswith(("min", "max")):
                continue
            effect = blocks(v * dy)
            rate = np.bincount(j, weights=v)[j] / np.bincount(j)[j]
            lost = v @ ((a == 1) & (b < 1))
            diff = v - tests["fixed"][0]
            fit[name] = dict(
                score=baseline + effect,
                gain=effect,
                vs_rate=blocks((v - rate) * dy),
                vs_random=blocks((v - tests["uniform"][0]) * dy),
                vs_stop=blocks((v - tests["single"][0]) * dy),
                vs_fixed=blocks(diff * dy),
                vs_pool=blocks((v - tests["pooled"][0]) * dy),
                vs_random_next=blocks((v - tests["random_next"][0]) * dy),
                vs_refute=blocks((v - tests["ff"][0]) * dy),
                grants=v.sum(),
                ties=tie.sum(),
                plies=avg(cost),
                new=v @ ((a != 1) & (b == 1)),
                lost=lost,
                retention=100 * (wins - lost) / wins,
                better=v @ (dy > 0),
                worse=v @ (dy < 0),
                neutral=v @ (dy == 0),
            )
        models.append(fit)
        after = tests["learned"][0]

        def compare(k):
            change = after - tests[k][0]
            return dict(
                changed=int(np.count_nonzero(change)),
                better=int(sum(change * dy > 0)),
                worse=int(sum(change * dy < 0)),
                neutral=int(sum((change != 0) & (dy == 0))),
            )

        repl = [x[0] for x in go["context"]]
        authority.append(
            dict(
                order=order,
                replacements=sum(k is not None for k in repl),
                reasons=dict(
                    Counter(
                        tuple_reason for v in go["context"] for tuple_reason in v[1]
                    )
                ),
                vs_stop=compare("single"),
                vs_fixed=compare("fixed"),
                vs_direct=compare("direct"),
            )
        )
    summary = {}
    for name in models[0]:
        summary[name] = {
            k: (bounds(v) if v.ndim == 2 else avg(v))
            for k in models[0][name]
            for v in [np.array([f[name][k] for f in models])]
        }
    overlap = [
        int(bytes.fromhex(arm["test"][suffix][0])[1] in arm["pool"])
        for *_, z in rows
        for arm in z[4]
    ]
    return dict(
        baseline=bounds([baseline] * 6),
        wins=wins,
        offers=len(rows),
        opportunities=[int(sum(dy == m)) for m in (-1, -0.5, 0, 0.5, 1)],
        overlap=sum(overlap),
        authority=authority,
        methods=summary,
    )


def run(fresh):
    assert seal() == g.load(out / "freeze.json")
    games = sum([panel(i) for i in range(6, 10)], [])
    values = public(games, "examread") if fresh else g.load(out / "examread.gz")
    inputs = list(exposed(games, values))
    grants = assess_inputs(games, inputs, fresh)
    for i, name in enumerate(["natural", "disjoint"]):
        result = score(games, grants, inputs, i)
        g.write(out / (name + ".json"), result)
        print(
            name,
            result["methods"]["learned"]["vs_random"]["batches"],
            result["methods"]["learned"]["gain"]["batches"],
        )


if __name__ == "__main__":
    run("--workers" in sys.argv)
