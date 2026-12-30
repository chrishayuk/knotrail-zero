"""Only self-play visit records are used for all nine fits."""

from ledger import save, archive
from rollouts import roots, parse
from judge import context, stage, payload
from queries import Address, from_batch, pairs
from acquire import training
from learn_questions import fit
from cross import data
import json
import numpy as np
import sys


def samples(task, k):
    if task == "six":
        n = 3840
        boards = roots(685000 + k, n, f"practice-{k}.txt")
        q = from_batch(Address(k, boards))
        a, c = q.moves.T
        v = list(parse(f"practice-{k}.gz"))
        assert len(v) == n * 4
        vis = np.array(
            [[z[a[i % n]], z[c[i % n]], max(z.values())] for i, z in enumerate(v)]
        ).reshape(4, n, 3)
        dx = vis[:, :, 1] - vis[:, :, 0]
        return (
            q,
            np.arange(n) // 20,
            (vis[:, :, 0] < vis[:, :, 2]).mean(0),
            (dx > 0).mean(0),
            (dx > 0).all(0).astype(int) - (dx < 0).all(0),
        )
    if task == "cross":
        q, g, y, opt = data(k, True)
        ids = np.select(
            [g < 40, g < 80, g < 104],
            [g, g - 40 + 64, g - 80 + 128],
            default=g - 104 + 160,
        )
    else:
        b, target = training(k)
        ids = []
        for row in archive.prior.lines(f"experience-{k}.gz"):
            v = list(map(int, row.split()))
            if len(v) >= 8 and (v[2] | v[3]).bit_count() < 60:
                ids.append(v[0])
        np.random.default_rng(680010 + k).shuffle(ids)
        ids = np.array(ids)
        q = from_batch(b)
        y = target[pairs(b)]
        opt = np.maximum.reduceat(target, b.starts)
    return q, ids, y[:, 0] < opt, y[:, 1] > y[:, 0], np.sign(y[:, 1] - y[:, 0])


def ridge(x, y, penalty):
    reg = np.eye(x.shape[1]) * penalty
    reg[0, 0] = 0.01
    return np.linalg.solve(x.T @ x + reg, x.T @ y)


def learn(task, k):
    q, ids, risk, better, y = samples(task, k)
    train = ids < 128
    calibrate = (ids >= 128) & (ids < 160)
    route = ids >= 160
    cuts = np.quantile(q.gap[train], [0.25, 0.5, 0.75]).tolist()
    z = context(q, cuts)
    cheap = ridge(z[train], np.column_stack((risk, better, y))[train], 32)
    prior = z @ cheap[:, 2]
    cfg = dict(cuts=cuts, cheap=cheap.tolist(), packs=[])
    activations = []

    def pack(rules, x, labels):
        mat = np.column_stack((z, x))
        weights = ridge(mat[train], labels[train], 32)
        prediction = mat @ weights
        limits = [1e6, *np.linspace(0.3, -0.15, 19)]
        cut = float(
            max(limits, key=lambda c: labels[calibrate & (prediction > c)].sum())
        )
        cfg["packs"].append(
            dict(
                rules=rules,
                w=weights[len(z[0]) :].tolist(),
                bias=weights[: len(z[0])].tolist(),
                cut=cut,
            )
        )
        return prediction, cut

    results = []
    for op in range(4):
        rules = fit(q, ids, y, k, op)["rules"]
        x = q.ask(rules).astype(float) / 64
        activations.append(x)
        prediction, cut = pack(rules, x, y)
        results.append(prediction > cut)
    # Estimate the signed marginal return of each investigation compared to the cheap policy.
    swap = np.column_stack(results)
    rewards = y[:, None] * (swap.astype(int) - (prior > 0)[:, None])
    cfg["value"] = ridge(z[route], rewards[route], 96).tolist()
    *_, est, path = stage(q, cfg)
    use = est.max(1) > 0
    cfg["share"] = float(use[route].mean())
    cfg["margin"] = (
        float(np.quantile(q.gap[route], cfg["share"])) if cfg["share"] else -1
    )
    # Compress the adaptive teacher into one reusable pack, without exposing assessment labels.
    verdict = np.where(use, swap[np.arange(len(ids)), path], prior > 0)
    target = 2.0 * verdict - 1
    x = np.column_stack(activations)
    residual = target[train] - z[train] @ ridge(z[train], target[train], 32)
    pool = x[train]
    norm = (pool * pool).sum(0) + 32
    picked = []
    for _ in range(24):
        gradient = residual @ pool
        rank = abs(gradient) / np.sqrt(norm)
        rank[picked] = -1
        j = int(rank.argmax())
        picked.append(j)
        residual -= pool[:, j] * gradient[j] / norm[j]
    rules = [a for p in cfg["packs"] for a in p["rules"]]
    pack([rules[i] for i in picked], x[:, picked], target)
    if task == "mixed":
        # Late practice streams are independent of mixed training. Keep gates, weights, paths fixed.
        later, g, _, _, label = samples("six", k)
        _, _, baseline, expected, choice = stage(later, cfg)
        test = g >= 160
        advice = np.column_stack(
            [payload(later, cfg, i) > p["cut"] for i, p in enumerate(cfg["packs"])]
        )
        gain = (advice.astype(int) - baseline[:, None]) * label[:, None]
        cfg["later"] = gain[test].sum(0).tolist()
        cfg["earlier"] = rewards[route].sum(0).tolist()
    save(f"{task}-{k}.json", json.dumps(cfg) + "\n")
    print(task, k, cfg["share"], cfg.get("later"), flush=True)


if __name__ == "__main__":
    for task in sys.argv[1:]:
        for k in range(3):
            learn(task, k)
