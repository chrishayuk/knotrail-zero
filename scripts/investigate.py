"""Offline scheduling on blinded streams of Zero searches. No external answers."""

from pathlib import Path
import numpy as np
from scipy.special import ndtr, xlogy
import sys
import time
import csv

lab = Path("work/investigate")
root = Path("results/investigate")
arms = "visits binary mean supported challenge uniform random info carry".split()
margin = 1000  # rewards in units of 1e-4
bits = np.left_shift(np.uint64(1), np.arange(49, dtype=np.uint64)).reshape(7, 7)


class Bank:
    def __init__(self, seed):
        files = (lab / f"bank-{seed}.txt").read_text().splitlines()
        source = (
            (
                Path(f"work/zero-iii/path-{seed}.txt")
                if seed
                else Path("results/structure/paths.txt")
            )
            .read_text()
            .splitlines()
        )
        assert len(source) == len(files)
        n = len(files)
        self.s = []
        self.stage = np.zeros(n, int)
        self.value = np.zeros((n, 7, 8), dtype=np.int16)
        self.reply = np.full((n, 7, 8), -1, dtype=np.int8)
        self.end = np.zeros((n, 7, 8), bool)
        self.legal = np.zeros((n, 7), bool)
        self.funded = np.zeros((n, 7), bool)
        for i, (a, b) in enumerate(zip(files, source, strict=True)):
            f = b.split()
            self.stage[i] = int(f[0]) // 256 if seed else 0
            s, *cells = a.split()
            assert s == f[1 if seed else 2]
            self.s.append(s)
            cols = [j for j in range(7) if s.count(str(j)) < 6]
            for c, row in zip(cols, cells, strict=True):
                self.legal[i, c] = True
                if row.startswith("T"):
                    self.value[i, c, :] = 10000 * int(row[1:])
                    continue
                self.funded[i, c] = True
                probes = row.split(",")
                assert len(probes) == 8
                for j, x in enumerate(probes):
                    self.value[i, c, j] = int(x[1:].rstrip("!"))
                    self.reply[i, c, j] = int(x[0])
                    self.end[i, c, j] = x.endswith("!")
        assert (abs(self.value) <= 10000).all()


def bounds(x, count):
    """Each half has one to three trials. Hidden trials contribute nothing."""
    take = np.arange(6) < count[:, :, None]
    score = (x[:, :, :6] * take).reshape(*count.shape, 3, 2).sum(2) / (
        count[:, :, None] / 2
    )
    return score.min(2), score.max(2)


def relations(low, high, legal):
    return (
        (low[:, :, None] > high[:, None, :] + margin)
        & legal[:, :, None]
        & legal[:, None, :]
    )


def static(x, legal, arm):
    q = x[:, :, [0, 1, 6, 7]] if arm == "challenge" else x[:, :, :4]
    m = q.mean(2)
    if arm in ("binary", "visits"):
        good = m >= np.where(legal, m, -np.inf).max(1, keepdims=True) - margin
        return (
            good[:, :, None] & ~good[:, None, :] & legal[:, :, None] & legal[:, None, :]
        )
    if arm == "mean":
        return relations(m, m, legal)
    if arm == "uniform":
        return relations(*bounds(x, np.full(legal.shape, 4)), legal)
    assert arm in ("supported", "challenge")
    return relations(q.min(2), q.max(2), legal)


def unresolved(r, legal):
    return (
        legal[:, :, None]
        & legal[:, None, :]
        & ~(r | r.swapaxes(1, 2))
        & ~np.eye(7, dtype=bool)
    )


def transitions(r, z):
    a = r | r.swapaxes(1, 2)
    b = z | z.swapaxes(1, 2)
    return [int((z & ~a).sum()), int((r & ~b).sum()), int((r & z.swapaxes(1, 2)).sum())]


def entropy(mu, var):
    sd = np.sqrt(var)
    low = ndtr((-margin - mu) / sd)
    high = ndtr((mu - margin) / sd)
    mid = np.maximum(0.0, 1.0 - low - high)
    return -(xlogy(low, low) + xlogy(high, high) + xlogy(mid, mid))


def information(x, count, funded, eligible, open_pairs):
    # Gaussian approximation to the expected change in entropy of the three
    # possible margin relations, summed over still open comparisons.
    take = np.arange(6) < count[:, :, None]
    means = (x[:, :, :6] * take).sum(2) / count
    sample = ((x[:, :, :6] - means[:, :, None]) ** 2 * take).sum(2) / (count - 1)
    var = np.where(funded, (sample + margin**2) / count, 0.0)
    p, i, j = np.where(open_pairs & eligible[:, :, None])
    before = var[p, i] + var[p, j]
    reduction = var[p, i] * 2 / (count[p, i] + 2)
    mu = means[p, i] - means[p, j]
    nodes, weights = np.polynomial.hermite.hermgauss(5)
    gain = entropy(mu, before)
    for z, w in zip(nodes, weights):
        gain -= (
            w
            / np.sqrt(np.pi)
            * entropy(mu + z * np.sqrt(2 * reduction), before - reduction)
        )
    scores = np.zeros_like(means)
    np.add.at(scores, (p, i), np.maximum(gain, 0))
    return scores


def schedule(b, seed, stage, arm, n, first, previous):
    legal = b.legal[:n]
    funded = b.funded[:n]
    x = b.value[:n]
    count = np.full((n, 7), 2, dtype=np.int8)
    if first:
        count[:first] = np.fromfile(
            lab / f"{arm}-{seed}-{stage - 1}.u8", dtype=np.int8
        ).reshape(first, 7)
    old = relations(*bounds(x, count), legal)
    budget = int(funded[first:].sum())
    rng = np.random.default_rng(seed * 10 + stage)
    for k in (budget // 2, budget - budget // 2):
        r = relations(*bounds(x, count), legal)
        un = unresolved(r, legal)
        eligible = funded & (count < 6)
        eligible[:first] &= un[:first].any(2) if arm == "carry" else False
        if arm == "random":
            priority = rng.random(count.shape)
        else:
            priority = information(x, count, funded, eligible, un)
            # Zero-information ties fall back to random current actions.
            priority[:first][priority[:first] <= 0] = -1
            priority += rng.random(count.shape) * 1e-12
        idx = np.flatnonzero(eligible)
        assert len(idx) >= k
        chosen = idx[np.argsort(-priority.ravel()[idx])[:k]]
        count.flat[chosen] += 2
    count.tofile(lab / f"{arm}-{seed}-{stage}.u8")
    r = relations(*bounds(x, count), legal)
    spent = int((count * funded).sum())
    assert spent == 4 * int(funded.sum())
    assert np.array_equal(previous, old[:first]) if first else True
    trace = [
        seed,
        stage,
        arm,
        n,
        spent * 32,
        int(((count[:first] * funded[:first]).sum() - 4 * funded[:first].sum()) * 32),
        *transitions(old[:first], r[:first]),
        *transitions(old[first:], r[first:]),
        int(r.sum()),
        int(unresolved(r, legal).sum() // 2),
    ]
    return r, trace


def run(seed):
    b = Bank(seed)
    with (root / f"schedule-{seed}.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            "history stage arm rows cumulative_simulations old_simulations old_resolved old_reopened old_reversed new_resolved new_reopened new_reversed supported unresolved".split()
        )
        for arm in arms:
            start = time.process_time()
            prev = None
            first = 0
            for stage in range(1, 5):
                n = int((b.stage < stage).sum())
                legal = b.legal[:n]
                if arm in ["info", "carry", "random"]:
                    rel, trace = schedule(b, seed, stage, arm, n, first, prev)
                    out.writerow(trace)
                else:
                    rel = static(b.value[:n], legal, arm)
                assert not (rel & rel.swapaxes(1, 2)).any()
                code = (rel * bits).sum((1, 2))
                code.astype("<u8").tofile(lab / f"{arm}-{seed}-{stage}.bin")
                prev = rel
                first = n
            print(seed, arm, prev.sum(), time.process_time() - start, flush=True)


if __name__ == "__main__":
    run(int(sys.argv[1]))
