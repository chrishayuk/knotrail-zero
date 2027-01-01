"""Blind shared screening. No terminal labels, named term pairs or witness games."""

from journal import save, lines, table
from score import Batch, names, first_duel
import numpy as np
import json

width = 24
pool = 96


def dataset(k):
    samples = [
        list(map(int, r.split()))
        for r in lines(f"experience-{k}.gz")
        if len(r.split()) >= 8
    ]
    b = Batch(k, [(r[2], r[3]) for r in samples])
    assert np.array_equal(b.moves, np.concatenate([r[4::2] for r in samples]))
    y = np.concatenate([r[5::2] for r in samples]) / 511
    assert np.allclose(np.add.reduceat(y, b.starts), 1.0)
    return b, y, np.array([r[0] for r in samples])


def residual(b, y, z):
    ex = np.exp(z - np.maximum.reduceat(z, b.starts)[b.group])
    return y - ex / np.add.reduceat(ex, b.starts)[b.group]


def screen(b, delta):
    # The same moment tables cover every possible singleton and pair across all gates.
    a = np.ascontiguousarray(b.flags[:, :-1], dtype=float)
    n = a.shape[1]
    arms = [[] for _ in range(4)]
    x, y = np.triu_indices(n, 1)
    for j, c in enumerate(b.context.T):
        grad = a.T @ (a * (delta * c)[:, None])
        energy = a.T @ (a * (c * c / b.sizes[b.group])[:, None])
        rank = np.abs(grad) / np.sqrt(energy + 3)
        rank[energy < 4] = -1
        if j == 0:
            arms[0] = [(rank[i, i], i, n, 0) for i in range(n)]
        arm = 1 if j == 0 else 2 if j < first_duel else 3
        top = np.argsort(-rank[x, y], kind="stable")[:pool]
        arms[arm].extend((rank[x[i], y[i]], int(x[i]), int(y[i]), j) for i in top)
    for bank in arms:
        best = sorted(bank, key=lambda row: -row[0])[:pool]
        assert best[-1][0] > 0
        yield [list(row[1:]) for row in best]


def fit(b, y, bank):
    mat = np.ascontiguousarray(b.features(bank), dtype=float)
    energy = (1 / b.sizes[b.group]) @ (mat * mat) + 3
    z = b.base.copy()
    rules, weights = [], []
    active = np.ones(pool)
    for _ in range(width):
        gradient = residual(b, y, z) @ mat
        i = np.argmax(np.abs(gradient) / np.sqrt(energy) * active)
        assert active[i]
        active[i] = 0
        step = float(np.clip(0.7 * gradient[i] / energy[i], -0.5, 0.5))
        rules.append(bank[i])
        weights.append(step)
        z += mat[:, i] * step
    assert np.allclose(z, b.logits((rules, weights)))
    return rules, weights


def train(k):
    b, y, ids = dataset(k)
    assert set(ids) == set(range(192))
    arms = [fit(b, y, bank) for bank in screen(b, residual(b, y, b.base))]
    save(f"models-{k}.json", json.dumps(arms) + "\n")
    result = []
    for name, z in zip(names, b.predictions(k), strict=True):
        a = z - np.maximum.reduceat(z, b.starts)[b.group]
        loss = np.log(np.add.reduceat(np.exp(a), b.starts)) - np.add.reduceat(
            a * y, b.starts
        )
        result.append([k, name, len(ids), len(y), loss.mean()])
    print(result, flush=True)
    return result


if __name__ == "__main__":
    table(
        "training.csv",
        "history arm decisions actions visit_cross_entropy",
        [r for k in range(3) for r in train(k)],
    )
