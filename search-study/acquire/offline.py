"""Sealed batch learner. No imports of the board, teacher, prior studies or examiner."""

from common_acq import out, store, sha
from program import evaluate, pick, segment
import json
import time
import numpy as np

arms = ["promote", "flat", "atomic", "uniform", "discard"]
cycles = 12
width = 8


def open_file(k):
    seal = json.loads((out / "seal.json").read_text())
    p = out / f"features-{k}.npz"
    assert sha(p) == seal[p.name]
    with np.load(p, allow_pickle=False) as data:
        b = dict(data)
    b["f"] = np.unpackbits(b["f"], axis=1, bitorder="little", count=263).astype(bool)
    assert len(b["six"]) == 6144 and np.array_equal(np.unique(b["r"]), np.arange(6144))
    assert (np.bincount(b["r"], b["count"]) == 99).all()
    assert (np.bincount(b["r"], b["x"][:, 7]) == 1).all()
    return b


class Pool:
    def __init__(self, b):
        self.b = b
        self.r = b["r"]
        self.start = np.r_[0, np.flatnonzero(np.diff(self.r)) + 1]
        self.n = np.bincount(self.r)
        self.x = self.center(b["x"])
        self.raw = np.log1p(b["count"].astype(float))
        self.y = self.center(self.raw)
        self.maximum = np.maximum.reduceat(self.raw, self.start)
        self.lead = b["x"][:, 7]
        self.f = np.ascontiguousarray(b["f"].T)

    def center(self, x):
        mean = np.add.reduceat(x, self.start, axis=0) / self.n.reshape(
            (-1,) + (1,) * (x.ndim - 1)
        )
        return x - mean[self.r]

    def quality(self, scores):
        choice = pick(self.r, scores)
        return self.raw[choice]


def first_pass(tr, va):
    w = np.linalg.solve(tr.x.T @ tr.x + 16 * np.eye(tr.x.shape[1]), tr.x.T @ tr.y)
    saved = {"head": [0.0] * 7 + [1.0, 0.0, 0.0, 0.0], "terms": []}
    candidates = [saved] + [
        dict(head=(w + penalty * np.eye(11)[7]).tolist(), terms=[])
        for penalty in (1.0, 0.5, 0.25, 0.125, 0.0)
    ]
    return max(candidates, key=lambda p: va.quality(evaluate(va.b, p)).sum())


def grow(tr, current, arm, locked, rng, budget):
    # All candidate construction and weight fitting uses the acquisition slice.
    # Contexts used for discovery never include validation or qualification rows.
    base = evaluate(tr.b, current)
    missed = tr.quality(base) < tr.maximum
    focus = np.ones(len(missed))
    if arm == "discard":
        focus[locked] = 0
    if arm != "uniform":
        focus[missed] *= 2.5
    focus *= rng.uniform(0.4, 1.6, len(missed))
    mult = focus[tr.r]
    residual = tr.y - tr.center(base)
    atoms = len(tr.f)
    flags = list(tr.f)
    depths = [0] * atoms
    for a, c, neg, w, d in current["terms"]:
        flags.append(flags[a] if c < 0 else flags[a] & (flags[c] ^ neg))
        depths.append(d)
    library = np.ascontiguousarray(flags)
    eligible = np.arange(atoms)
    if arm not in ("flat", "atomic"):
        eligible = np.r_[
            eligible, [i for i in range(atoms, len(depths)) if 0 < depths[i] < 4]
        ].astype(int)
    # Weighted residual screening followed by paired candidate generation.
    g = np.einsum("ij,j->i", library, mult * residual)
    mass = library.sum(1) + 32
    merit = abs(g) / np.sqrt(mass)
    hot = eligible[np.argsort(-merit[eligible], kind="stable")[:32]]
    alt = np.r_[hot, rng.choice(eligible, size=48, replace=False)]
    promoted = eligible[eligible >= atoms]
    pairs = [(int(i), -1, False) for i in range(atoms)]
    if arm != "atomic":
        a = rng.choice(alt, budget)
        if len(promoted):
            a[: budget // 3] = rng.choice(promoted, budget // 3)
        c = rng.choice(alt, budget)
        for i, j, neg in zip(a, c, rng.integers(0, 2, budget)):
            if i != j:
                pairs.append((int(i), int(j), bool(neg)))
    # Score the entire offer against the current residual. Recompute the best
    # candidates after each chosen increment to penalise redundant distinctions.
    skip = {(a, c, t) for a, c, t, _, _ in current["terms"]}
    pairs = list(dict.fromkeys(p for p in pairs if p not in skip))

    def matrix(block):
        z = np.stack(
            [
                library[i] if j < 0 else library[i] & (library[j] ^ t)
                for i, j, t in block
            ],
            axis=1,
        )
        return np.ascontiguousarray(tr.center(z.astype(float)).T)

    def stats(z):
        norm = 24 + np.einsum("ij,j,ij->i", z, mult, z)
        grad = z @ (residual * mult)
        return norm, abs(grad) / np.sqrt(norm)

    ratings = []
    for s in range(0, len(pairs), 64):
        z = matrix(pairs[s : s + 64])
        ratings.extend(stats(z)[1])
    # Optionally retain equivalent expressions. No board table in deployment.
    shortlist = [pairs[i] for i in np.argsort(-np.array(ratings), kind="stable")[:64]]
    z = matrix(shortlist)
    norm, _ = stats(z)
    terms = []
    for _ in range(width):
        g = z @ (residual * mult)
        j = int((abs(g) / np.sqrt(norm)).argmax())
        a, c, t = shortlist[j]
        d = 0 if c < 0 else 1 + max(depths[a], depths[c])
        w = float(0.75 * g[j] / norm[j])
        residual -= w * z[j]
        norm[j] = np.inf
        terms.append((a, c, t, w, d))
    return terms, len(pairs)


def run(k, tr, va, arm, seed, initial, attempts, budget):
    current = initial
    bank = [current]
    log = []
    lock = tr.quality(evaluate(tr.b, current)) < tr.maximum
    previous = lock
    ever = ~lock
    for wave in range(1, cycles + 1):
        t = time.process_time()
        parent_score = evaluate(va.b, current)
        baseline = va.quality(parent_score)
        best = baseline.sum()
        selected = current
        work = 0
        for j in range(attempts):
            rng = np.random.default_rng([753001, k, seed, wave, j])
            additions, cost = grow(tr, current, arm, lock, rng, budget)
            work += cost
            offer = dict(head=current["head"], terms=current["terms"] + additions)
            dz = evaluate(va.b, offer) - parent_score
            for rate in (0.25, 0.5, 1.0, 1.75):
                quality = va.quality(parent_score + rate * dz).sum()
                if quality > best + 1e-9:
                    selected = dict(
                        head=current["head"],
                        terms=current["terms"]
                        + [(a, c, t, w * rate, d) for a, c, t, w, d in additions],
                    )
                    best = quality
        current = selected
        assert abs(va.quality(evaluate(va.b, current)).sum() - best) < 1e-7
        hit = tr.quality(evaluate(tr.b, current)) == tr.maximum
        log.append(
            dict(
                wave=wave,
                trials=work,
                accepted=bool(best > baseline.sum() + 1e-9),
                gain=float(best - baseline.sum()),
                support=float(best),
                initially_missed=int(lock.sum()),
                resolved=int((lock & hit).sum()),
                first=int((~ever & hit).sum()),
                recovered=int((ever & previous & hit).sum()),
                lost=int((~previous & ~hit).sum()),
                seconds=round(time.process_time() - t, 4),
            )
        )
        ever |= hit
        previous = ~hit
        bank.append(current)
    return dict(log=log, bank=bank)


def train(k, seed, attempts, budget, which=arms):
    b = open_file(k)
    for phase, mask in [("six", b["six"]), ("early", ~b["six"])]:
        tr, va = [
            Pool(segment(b, mask & group))
            for group in [np.arange(6144) < 4608, np.arange(6144) >= 4608]
        ]
        initial = first_pass(tr, va)
        for arm in which:
            name = f"{seed}-{k}-{phase}-{arm}.json"
            if (out / name).exists():
                continue
            result = run(k, tr, va, arm, seed, initial, attempts, budget)
            store(
                name,
                dict(
                    result,
                    seed=seed,
                    history=k,
                    arm=arm,
                    phase=phase,
                    attempts=attempts,
                    budget=budget,
                ),
            )
            print(
                name,
                len(result["bank"][-1]["terms"]),
                round(sum(step["seconds"] for step in result["log"]), 2),
                flush=True,
            )


if __name__ == "__main__":
    for k in range(3):
        train(k, 0, 4, 768)
