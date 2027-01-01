"""Paired incremental outcomes and constrained hindsight, downstream of both freezes."""

import numpy as np
from evidence15 import read, out, put, cpu, receipt, families
from fit15 import targets, sizes
from learn13 import predict
from exam15 import check
from statistics import mean


def teach(keys, i):
    result = []
    for k in keys:
        d = read(out / f"teach-{i}-{k}.gz")
        gain, success = targets([r[-1] for r in d["rows"]])
        f = np.array(d["scores"])[:, 0]
        result.append([gain, success, f])
    return np.array(result)


def assessment(keys, i):
    models = read(out / "matched.gz")
    rows = []
    for key in keys:
        d = read(out / f"exam-{i}-{key}.gz")
        a = []
        for t, r in zip(d["trace"], d["proof"], strict=True):
            f, _, v, *_ = t
            z = dict(xiv=v[7], xiii=v[8], local=v[6], delta=(r[2][1] - r[1][1]) / 2)
            for tag in models[0]:
                z[tag] = mean(predict(m[tag]["trees"], f) for m in models)
            a.append(z)
        rows.append(a)
    return {
        tag: np.array([[x[tag] for x in term] for term in rows]) for tag in rows[0][0]
    }


def indices(score, ties):
    return np.lexsort((ties.ravel(), -score.ravel()))


def order(x, ties):
    return np.lexsort((ties, -x))


def stats(x, d, ties, base, budget, chosen=None):
    if chosen is None:
        chosen = indices(x, ties)[:budget]
    z = d.ravel()[chosen]
    quotas = np.bincount(chosen // d.shape[1], minlength=len(d))
    positions = order(base, ties)
    value = [
        float(d[j, p[:q]].sum()) for j, (q, p) in enumerate(zip(quotas, positions))
    ]
    own = np.array(
        [
            d[j].ravel()[p[:q]].sum()
            for j, (q, p) in enumerate(zip(quotas, order(x, ties)))
        ]
    )
    assert abs(sum(own) - sum(z)) < 1e-8
    return dict(
        value=float(z.sum()),
        quotas=quotas.tolist(),
        with_xiv=sum(value),
        term_values=own.tolist(),
        kept=int((z > 0).sum()),
        prevented=int((d < 0).sum() - (z < 0).sum()),
        mse=float(np.mean((x - d) ** 2)),
        positive=int((x > 0).sum()),
        positive_value=float(d[x > 0].sum()),
    )


def oracle(d, rank, budget):
    # The k-th switch requires all earlier switches for the same term.
    frontier = np.array([0.0])
    steps = []
    for a, p in zip(d, rank):
        cost = np.r_[0.0, np.cumsum(a[p])]
        mat = np.full((len(cost), len(frontier) + len(cost) - 1), -np.inf)
        for j, x in enumerate(cost):
            mat[j, j : j + len(frontier)] = x + frontier
        steps.append(mat.argmax(axis=0))
        frontier = mat.max(axis=0)
    q = []
    k = budget
    for step in reversed(steps):
        q.append(int(step[k]))
        k -= q[-1]
    q.reverse()
    assert k == 0 and sum(q) == budget
    assert sum(z[o[:a]].sum() for z, o, a in zip(d, rank, q)) == frontier[budget]
    best = np.r_[0.0, np.cumsum(np.sort(d.ravel())[::-1])]
    assert (best >= frontier).all()
    return dict(
        points=float(frontier[budget]),
        quotas=q,
        unrestricted=float(best[budget]),
        frontier=frontier.tolist(),
        free=best.tolist(),
    )


def bootstrap(d, f, ties, training, seed):
    rng = np.random.default_rng(seed)
    n = 32
    terms, w = d.shape
    t = np.arange(terms)[None, :, None]
    diff = []
    e = training[:, 0, :n] - training[:, 2, :n]
    for _ in range(40):
        adj = e[t, rng.integers(n, size=(50, terms, n))].sum(axis=2) / (n + 8)
        j = rng.integers(w, size=(50, terms, w))
        a = f[t, j]
        y = d[t, j].reshape(50, -1)
        r = ties[t, j].reshape(50, -1)

        def total(scores):
            ix = np.lexsort((r, -scores.reshape(50, -1)))[:, : terms * 32]
            return np.take_along_axis(y, ix, axis=1).sum(axis=1)

        diff.extend((total(a + adj[:, :, None]) - total(a)) * 100 / d.size)
    return np.quantile(diff, [0.025, 0.975]).tolist()


def analysis(kind, i):
    keys = read(out / "offers.json")[kind]
    n = len(keys)
    budget = n * 32
    scores = assessment(keys, i)
    d = scores.pop("delta")
    f = scores["xiv"]
    seed = 194000000 + families.index(kind) * 100 + i
    ties = np.random.default_rng(seed).permutation(d.size).reshape(d.shape)
    rank = order(f, ties)
    z = {k: stats(x, d, ties, f, budget) for k, x in scores.items()}
    uniform = np.array([j * 192 + p for j, v in enumerate(rank) for p in v[:32]])
    z["equal"] = stats(f, d, ties, f, budget, uniform)
    y = teach(keys, i)
    frozen = read(out / "offsets.json")
    for count in sizes:
        for tag in ["offset", "safe", "raw", "gain", "success"]:
            b = np.array([frozen[f"{i}-{k}"][str(count)][tag] for k in keys])
            if tag == "offset":
                assert np.allclose(
                    b, (y[:, 0, :count] - y[:, 2, :count]).sum(axis=1) / (count + 8)
                )
            x = f + b[:, None]
            if tag in ["gain", "success"]:
                x = np.broadcast_to(b[:, None], d.shape)
                p = np.lexsort((ties.ravel(), -f.ravel(), -x.ravel()))[:budget]
                result = stats(f, d, ties, f, budget, p)
                result.update(
                    mse=float(np.mean((x - d) ** 2)),
                    positive=int((x > 0).sum()),
                    positive_value=float(d[x > 0].sum()),
                )
            else:
                assert (order(x, ties) == rank).all()
                result = stats(x, d, ties, f, budget)
            assert result["value"] == result["with_xiv"]
            z[f"{tag}{count}"] = result
    opt = oracle(d, rank, budget)
    assert max(v["with_xiv"] for v in z.values()) <= opt["points"]
    diff = z["offset32"]["value"] - z["xiv"]["value"]
    ci = bootstrap(d, f, ties, y, seed + 1000000)
    print(
        kind,
        i,
        "XIV,calibrated,ideal,diff/100,ci",
        z["xiv"]["value"],
        z["offset32"]["value"],
        opt["points"],
        diff * 100 / d.size,
        ci,
        flush=True,
    )
    return dict(
        keys=keys,
        methods=z,
        best=opt,
        interval=ci,
        uplift=diff * 100 / d.size,
        uniform=float(d.sum() / 6),
        gain=int((d > 0).sum()),
        harm=int((d < 0).sum()),
    )


if __name__ == "__main__":
    check()
    t = cpu()
    result = {f"{kind}-{i}": analysis(kind, i) for kind in families for i in (0, 1)}
    put(out / "metrics.gz", result)
    receipt("analysis", t)
