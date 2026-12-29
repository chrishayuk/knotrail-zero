"""Learn reflection pairs by residual error or an unresolved comparison conflict."""

import random
import sys
import numpy as np
from pathlib import Path
from structure_pairs import data, root, lab

PARENT = Path("results/championship/direct.model")
OFFSETS = [(y, x) for y in range(-5, 6) for x in range(-6, 7) if (x, y) != (0, 0)]
INDEX = {o: i for i, o in enumerate(OFFSETS)}
BUDGET = 1536


def mirror(t):
    return tuple(sorted((y, -x, m) for y, x, m in t))


def strip(t):
    return tuple(sorted(tuple(map(int, s.split(","))) for s in t.split()[3:]))


def features(t, obs):
    mask = True
    for y, x, m in t:
        mask = mask & ((obs[INDEX[y, x]] & m) != 0)
    return mask


def panel(seed, hard):
    cases = data(seed)
    rng = random.Random(seed)
    # Both controls see the same uniform sample and the same conflict rows.
    lines = list(
        dict.fromkeys(
            [p for pair in hard for p, _, _ in pair] + rng.sample(list(cases), 2048)
        )
    )[:2048]
    obs = np.full((len(OFFSETS), len(lines), 7), 8, dtype="uint8")
    targets = np.zeros((len(lines), 7))
    yy, xx = np.asarray(OFFSETS).T
    position = {s: i for i, s in enumerate(lines)}
    for i, s in enumerate(lines):
        _, visits, _ = cases[s]
        board = np.full((6, 7), 1, dtype="uint8")
        height = [0] * 7
        for k, c in enumerate(map(int, s)):
            board[height[c], c] = 2 if k % 2 == len(s) % 2 else 4
            height[c] += 1
        for c, n in visits.items():
            y = height[c] + yy
            x = c + xx
            inside = (x >= 0) & (x < 7) & (y >= 0) & (y < 6)
            obs[inside, i, c] = board[y[inside], x[inside]]
            targets[i, c] = n / 511
    logits = np.zeros_like(targets)
    for row in PARENT.read_text().splitlines()[1:]:
        logits += float(row.split()[1]) * features(strip(row), obs)
    for i, s in enumerate(lines):
        for c in range(7):
            if c not in cases[s][1]:
                logits[i, c] = -np.inf
    p = np.exp(logits - logits.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    assert np.allclose(targets.sum(1), 1)
    ids = [[(position[s], a, b) for s, a, b in pair] for pair in hard]
    return obs, targets - p, p, ids


def proposals(stream, obs, parents, exclude):
    rng = random.Random(stream)
    pool = {}
    candidates = []
    rows = np.arange(obs.shape[1])
    for i, (t, depth) in enumerate(parents):
        for base in [t, mirror(t)]:
            hits = np.flatnonzero(features(base, obs))
            if len(hits):
                candidates.append((i, base, depth, hits))
    tries = 0
    while len(pool) < BUDGET:
        tries += 1
        assert tries < 100000
        recursive = bool(parents) and len(pool) < BUDGET // 2
        if recursive:
            parent, base, depth, hits = rng.choice(candidates)
            r, c = divmod(int(rng.choice(hits)), 7)
            if len(base) >= 7:
                continue
            size = 1
        else:
            base = ()
            parent, depth = -1, 0
            r = rng.randrange(len(rows))
            c = rng.randrange(7)
            size = rng.choice((1, 2, 2, 3, 3, 4))
        terms = list(base)
        for j in rng.sample(range(len(OFFSETS)), size):
            y, x = OFFSETS[j]
            v = int(obs[j, r, c])
            if v == 8 or any((dy, dx) == (y, x) for dy, dx, _ in terms):
                break
            mask = rng.choice([v, v, v | rng.choice((1, 2, 4))])
            terms.append((y, x, mask))
        if len(terms) != size + len(base):
            continue
        t = tuple(sorted(terms))
        flip = mirror(t)
        t = min(t, flip)
        if t == mirror(t) or t in exclude or t in pool:
            continue
        pool[t] = (parent, depth + 1)
    return pool


def grow(seed, kind, inputs):
    obs, error, p, pairs = inputs
    used = {
        min(strip(t), mirror(strip(t))) for t in PARENT.read_text().splitlines()[1:]
    }
    original = used.copy()
    learned = []
    output = []
    trace = []
    coverage = np.zeros(len(pairs), dtype=int)
    for step in range(4):
        pool = proposals(
            seed * 10 + step, obs, learned if kind == "recursive" else [], original
        )
        if kind != "recursive":
            from hashlib import sha256

            fingerprint = sha256(repr(list(pool)).encode()).hexdigest()
            if kind == "ordinary":
                (root / f"pool-{seed}-{step}.sha256").write_text(fingerprint + "\n")
            else:
                assert (
                    fingerprint
                    == (root / f"pool-{seed}-{step}.sha256").read_text().strip()
                )
        terms = list(pool)
        gain = np.zeros(len(terms))
        separates = np.zeros((len(terms), len(pairs)), dtype=bool)
        for i, t in enumerate(terms):
            for tpl in (t, mirror(t)):
                hits = features(tpl, obs)
                g = np.sum(error * hits)
                mass = np.sum(p * hits, axis=1)
                gain[i] += g * g / (np.sum(mass * (1 - mass)) + 1.0)
                for j, pair in enumerate(pairs):
                    if sum(int(hits[r, a]) - int(hits[r, b]) for r, a, b in pair) != 0:
                        separates[i, j] = True
        for pick in range(12):
            # Same measurements in both arms. Only the priority of unresolved
            # opposite preferences changes. After coverage, use residual gain.
            split = (separates & (coverage == 0)).sum(axis=1)
            eligible = [i for i, t in enumerate(terms) if gain[i] > 0 and t not in used]
            if kind == "recursive" and step > 0 and pick < 4:
                eligible = [i for i in eligible if pool[terms[i]][0] >= 0]
            i = max(
                eligible,
                key=lambda i: (int(split[i]) if kind != "ordinary" else 0, gain[i], -i),
            )
            t = terms[i]
            used.add(t)
            prior, depth = pool[t]
            trace.append(
                f"{step} {len(learned)} {prior} {depth} {int(split[i])} {gain[i]:.8f}"
            )
            learned.append((t, depth))
            coverage += separates[i]
            for expr in (t, mirror(t)):
                output.append(
                    "move-term 0.0 "
                    + str(201 + step)
                    + " "
                    + " ".join(f"{y},{x},{m}" for y, x, m in expr)
                )
    print(
        seed,
        kind,
        "hard",
        len(pairs),
        "split",
        int((coverage > 0).sum()),
        "depth",
        max(d for _, d in learned),
        flush=True,
    )
    (root / f"{kind}-{seed}.growth").write_text("\n".join(trace) + "\n")
    (lab / f"{kind}-{seed}.terms").write_text("\n".join(output) + "\n")


if __name__ == "__main__":
    seed = int(sys.argv[1])
    hard = []
    for r in (root / f"pairs-{seed}.txt").read_text().splitlines():
        s, y, c, t, b, d, _, relaxed, *_ = r.split()
        if relaxed == "0":
            hard.append([(s, int(y), int(c)), (t, int(b), int(d))])
    inputs = panel(seed, hard)
    for kind in ["ordinary", "structural", "recursive"]:
        grow(seed, kind, inputs)
