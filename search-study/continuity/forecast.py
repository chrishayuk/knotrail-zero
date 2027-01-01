"""Train a forward prediction of useful unplayed actions using search visits."""

from common import store, out, table
import numpy as np
import json
from learn import Model, Context
from train import records


def features(ms, z, f, a):
    chosen = z[ms == a]
    assert len(chosen) == 1
    delta = np.abs(z - chosen)
    return np.column_stack(
        [np.ones(len(ms)), z, z * chosen, delta, z * f, z * z, z == z.max(0)]
    )


class Plan:
    def __init__(self, k, w=None):
        self.w = (
            w
            if w is not None
            else np.array(json.loads((out / f"plan-{k}.json").read_text())["forecast"])
        )
        self.bank = np.zeros(65)
        self.age = np.zeros(65)

    def save(self, ms, z, f, a):
        # A surviving option may be refreshed or carried forward at a discount.
        p = np.maximum(0.0, features(ms, z, f, a) @ self.w)
        remembered = self.bank[ms] * 0.7
        old = self.age[ms]
        self.bank.fill(0.0)
        self.age.fill(0.0)
        self.bank[ms] = np.maximum(p, remembered)
        self.age[ms] = np.where(p >= remembered, 1, old + 1)
        self.bank[a] = self.age[a] = 0.0

    def inputs(self, ms, z, phase, static):
        p = self.bank[ms]
        leader = (p == p.max()) & (p > 0)
        return np.column_stack(
            (
                p,
                p * phase,
                leader,
                p[:, None] * z,
                leader[:, None] * z,
                p * static,
                p * (self.age[ms] > 1),
            )
        )


def fit(k):
    records_k = list(records(k))
    x = []
    y = []
    for old, nxt in zip(records_k, records_k[2:]):
        g, t, ms, z, f, _, a = old
        if g >= 80 or g != nxt[0] or len(ms) <= 1 or not len(nxt[2]):
            continue
        future = dict(zip(nxt[2], nxt[5]))
        x.append(features(ms, z, f, a)[ms != a])
        y.extend([future.get(m, 0.0) for m in ms if m != a])
    mat = np.vstack(x)
    w = np.linalg.solve(mat.T @ mat + np.eye(mat.shape[1]) * 2, mat.T @ np.array(y))
    model = Model(f"fit-{k}")
    features2 = []
    target = []
    logits = []
    valid = []
    for g, t, ms, z, f, visits, a in records_k:
        if g < 80:
            continue
        if t == 0:
            plans = [Plan(k, w), Plan(k, w)]
        if not len(ms):
            plans[t % 2] = Plan(k, w)
            continue
        p = plans[t % 2]
        if len(ms) > 1:
            static = model.decide(Context(), ms, z, f)[0][1]
            features2.append(p.inputs(ms, z, f, static))
            target.append(visits)
            logits.append(static)
            valid.append(g >= 96)
        p.save(ms, z, f, a)
    group = np.repeat(np.arange(len(target)), list(map(len, target)))
    start = np.flatnonzero(np.diff(group, prepend=-1))
    matrix = np.vstack(features2)
    y = np.concatenate(target)
    baseline = np.concatenate(logits)
    valid = np.array(valid)
    keep = (~valid[group]).astype(float)
    u = np.zeros(matrix.shape[1])

    def prob(z):
        v = z - np.maximum.reduceat(z, start)[group]
        e = np.exp(v)
        return e / np.add.reduceat(e, start)[group]

    for _ in range(8):
        q = prob(baseline + matrix @ u)
        mean = np.add.reduceat((q * keep)[:, None] * matrix, start, axis=0)
        h = (matrix.T * (q * keep)) @ matrix - mean.T @ mean + np.eye(len(u)) * 0.4
        u += np.linalg.solve(h, matrix.T @ ((y - q) * keep) - 0.4 * u)
    assert np.isfinite(u).all()
    store(
        f"plan-{k}.json",
        json.dumps(dict(forecast=w.tolist(), readout=u.tolist()), indent=1) + "\n",
    )
    return [
        k,
        len(x),
        len(mat),
        *[
            np.add.reduceat(-y * np.log(prob(z)), start)[valid].mean()
            for z in [baseline, baseline + matrix @ u]
        ],
    ]


if __name__ == "__main__":
    table(
        "plans.csv",
        "k transitions options board_loss plan_loss",
        [fit(k) for k in range(3)],
    )
