"""Offline selection of a question, its direction of influence and admission tests."""

from evidence import archive, save
from queries import pairs, from_batch
from acquire import training, proposals
import numpy as np
import json


def examples(k):
    b, y = training(k)
    ids = []
    for row in archive.prior.lines(f"experience-{k}.gz"):
        v = list(map(int, row.split()))
        if len(v) >= 8 and (v[2] | v[3]).bit_count() < 60:
            ids.append(v[0])
    np.random.default_rng(680010 + k).shuffle(ids)
    ab = pairs(b)
    return from_batch(b), np.array(ids), np.sign(y[ab[:, 1]] - y[ab[:, 0]])


def candidates(k, n, op):
    p = proposals(k)
    rng = np.random.default_rng(682010 + k)
    r = np.column_stack(
        (
            np.full(len(p), op),
            p[:, 1:5],
            rng.integers(n, size=len(p)),
            rng.integers(8, size=len(p)),
        )
    )
    if n != 254:
        r[:, [1, 2, 3]] = rng.integers(n, size=(len(r), 3))
    return r


def fit(q, ids, delta, k, op):
    train = ids < 128
    tune = (ids >= 128) & (ids < 160)
    confirm = (ids >= 160) & (ids < 192)
    assert sum(map(int, [train.sum(), tune.sum(), confirm.sum()])) == len(ids)
    rules = candidates(k, q.n, op)
    x = q.ask(rules, train)
    y = delta[train]
    gap = q.gap[train]
    # Within each margin and frozen-vote stratum, find tests separating conflicting preferences.
    cuts = np.quantile(gap, [0.25, 0.5, 0.75])
    strata = np.searchsorted(cuts, gap) * 8 + q.heads[train].astype(int) @ np.array(
        [1, 2, 4]
    )
    total = np.bincount(strata, weights=y)
    size = np.bincount(strata)
    residual = y - total[strata] / size[strata]

    def rank(mask):
        result = []
        for a in np.array_split(x, 32, axis=1):
            v = a[mask].astype(float) / 64
            result.extend((residual[mask] @ v) / np.sqrt(8 + (v * v).sum(0)))
        return np.array(result)

    lo = rank(ids[train] < 64)
    hi = rank(ids[train] >= 64)
    strength = np.where(lo * hi > 0, np.minimum(abs(lo), abs(hi)), 0.0)
    top = np.argsort(-strength, kind="stable")[:192]
    X = x[:, top].astype(float) / 64
    norm = 16 + (X * X).sum(0)
    # Fit an adjustment to the expected preference, retaining the empirical margin prior.
    prediction = total[strata] / size[strata]
    weights = []
    picked = []
    for _ in range(24):
        gradient = (y - prediction) @ X
        merit = abs(gradient) / np.sqrt(norm)
        merit[picked] = -1
        j = int(merit.argmax())
        picked.append(j)
        coef = float(0.75 * gradient[j] / norm[j])
        prediction += coef * X[:, j]
        weights.append(coef)
    bank = rules[top[picked]]
    config = dict(rules=bank.tolist(), w=weights)
    # Attach the fitted preference prior as a piecewise constant intercept.
    prior = np.divide(total, size, out=np.zeros_like(total), where=size > 0)
    prior = np.pad(prior, (0, 32 - len(prior)))
    config.update(prior=prior.tolist(), cuts=cuts.tolist())

    def confidence(mask):
        group = np.searchsorted(cuts, q.gap[mask]) * 8 + q.heads[mask].astype(
            int
        ) @ np.array([1, 2, 4])
        return prior[group] + q.ask(bank, mask) @ np.array(weights) / 64

    def threshold(z, dy):
        levels = [1e6, *np.linspace(0.4, -0.2, 25)]
        return float(max(levels, key=lambda t: dy[z > t].sum()))

    score = confidence(tune)
    config["cut"] = threshold(score, delta[tune])
    # Independently qualify whether the pre-lookup gap is small enough.
    score = confidence(confirm)
    rewards = delta[confirm] * (score > config["cut"])
    limits = [-1.0, *cuts, 1e6]
    gate = float(max(limits, key=lambda t: rewards[q.gap[confirm] <= t].sum()))
    config["gate"] = gate
    keep = q.gap[confirm] <= gate
    config["trust"] = threshold(score[keep], delta[confirm][keep])
    return config


def train(game, k, q, ids, delta):
    built = {}
    for op, key in enumerate(["local", "global", "located", "chain"]):
        cfg = fit(q, ids, delta, k, op)
        built[key] = cfg
        print(game, k, key, cfg["cut"], cfg["gate"], cfg["trust"], flush=True)
    save(f"{game}-{k}.json", json.dumps(built) + "\n")


if __name__ == "__main__":
    for k in range(3):
        train("othello", k, *examples(k))
