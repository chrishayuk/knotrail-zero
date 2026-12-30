"""Select addresses exclusively with UCT visit distributions on archived self-play."""

from logbook import prior, save, table
from fetch import Address, names, encode, evaluate, pack, WIDTH, N
from fit_judgement import residual
import numpy as np


def training(k):
    samples = [
        list(map(int, r.split()))
        for r in prior.lines(f"experience-{k}.gz")
        if len(r.split()) >= 8
    ]
    # An occupancy-only boundary independently excludes the entire late challenge.
    samples = [r for r in samples if (r[2] | r[3]).bit_count() < 60]
    rng = np.random.default_rng(680010 + k)
    rng.shuffle(samples)
    b = Address(k, [(r[2], r[3]) for r in samples])
    y = np.concatenate([r[5::2] for r in samples]) / 511
    assert np.array_equal(b.moves, np.concatenate([r[4::2] for r in samples]))
    assert np.allclose(np.add.reduceat(y, b.starts), 1)
    return b, y


def proposals(k):
    # Each family receives the same random gates, directions, probes and offsets.
    rng = np.random.default_rng(680110 + k)
    seen = set()
    rules = []
    while len(rules) < 3840:
        gate, loc, test = map(int, rng.integers(N, size=3))
        if loc == test or (gate, test) in seen:
            continue
        seen.add((gate, test))
        step = int(rng.integers(224))
        rules.append(
            [
                0,
                gate,
                loc,
                test,
                int(rng.integers(8)),
                step + (step >= 112),
                len(rules) % 24,
                0,
            ]
        )
    return np.array(rules, dtype=np.uint8)


def choose(v, op, count):
    if op == 1:
        return np.concatenate(
            [
                np.arange(i, len(v), WIDTH)[
                    np.argsort(-v[i::WIDTH], kind="stable")[: count // WIDTH]
                ]
                for i in range(WIDTH)
            ]
        )
    return np.argsort(-v, kind="stable")[:count]


def fit(b, y, bank, op):
    bank = bank.copy()
    bank[:, 0] = op
    subset = 384
    cut = b.starts[subset]
    delta = residual(b, y, b.base)
    prob = y - delta
    small = encode(b, b.field, cut)
    ranks = []
    for chunk in np.array_split(bank, 8):
        x = evaluate(small, chunk).astype(float) / 64
        ranks.extend(np.abs(delta[:cut] @ x) / np.sqrt(1 + prob[:cut] @ (x * x)))
    shortlist = bank[choose(np.array(ranks), op, 192)]
    # The same fixed expenditure for all arms. Damped coordinate steps.
    x = evaluate(b.data, shortlist).astype(float) / 64
    norm = prob @ (x * x) + 2
    active = np.ones(len(norm), bool)
    z = b.base.copy()
    rules = []
    weights = []
    for _ in range(WIDTH):
        grad = residual(b, y, z) @ x
        idx = np.argmax(np.where(active, abs(grad) / np.sqrt(norm), -1))
        active[idx] = False
        if op == 1:
            active[shortlist[:, 6] == shortlist[idx, 6]] = False
        step = float(np.clip(0.85 * grad[idx] / norm[idx], -0.8, 0.8))
        rules.append(shortlist[idx])
        weights.append(step)
        z += x[:, idx] * step
    return pack(rules, weights), z


def run(k):
    b, y = training(k)
    bank = proposals(k)
    pred = [b.base]
    for op, name in enumerate(names[1:7], 1):
        payload, z = fit(b, y, bank, op)
        save(f"{k}-{name}.bin", payload)
        pred.append(z)
        print(k, name, flush=True)
    result = []
    scores = b.predictions(k)
    assert np.allclose(pred, scores[:7], atol=1e-12, rtol=0)
    for name, z in zip(names, scores, strict=True):
        a = z - np.maximum.reduceat(z, b.starts)[b.group]
        loss = np.log(np.add.reduceat(np.exp(a), b.starts)) - np.add.reduceat(
            a * y, b.starts
        )
        result.append([k, name, len(loss), len(y), loss.mean()])
    return result


if __name__ == "__main__":
    table(
        "fit.csv",
        "history arm boards actions cross_entropy",
        [row for k in range(3) for row in run(k)],
    )
