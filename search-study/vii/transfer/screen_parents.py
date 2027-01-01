"""Teaching-only activation screens. Source folds 0..5 and 6..11 are disjoint."""

import random
import numpy as np
from collections import Counter
from fit import dest, lab, cpu, put, read
from data import out
from economy import home
from examine import batch

basis = [(a, b) for a in range(48) for b in range(a, 48) if a == b or a // 6 != b // 6]


def source(h):
    return read(out / f"run-{(h + 1) % 12}-D-32.json.gz")[-1]["terms"]


def samples(h):
    old = source(h)
    ids = [[], []]
    seen = set()
    for i in reversed(range(len(old))):
        k = tuple(old[i][1:4])
        if k not in seen:
            ids[int(k[2] >= 0)].append(i)
            seen.add(k)
    pool = []
    while len(pool) < 32 and any(ids):
        for collection in ids[::-1]:
            if collection and len(pool) < 32:
                pool.append(collection.pop(0))
    assert len(pool) == 32
    ordinary = list(dict.fromkeys((a, b) for _, a, b, *_ in old))
    rng = random.Random(68200101 + h)
    rest = [r for r in basis if r not in ordinary]
    rng.shuffle(rest)
    initial = (ordinary + rest)[:32]
    probes = [r for r in rest if r not in initial][:64]
    return pool, initial, probes


def feature_screen(h, task):
    old = source(h)
    pool, initial, probe = samples(h)
    blank = [t[:5] + [0] for t in old]
    bank = {"base": []}
    for j, i in enumerate(pool):
        parent = [r[:] for r in blank[: i + 1]]
        parent[i][-1] = 1
        bank[f"{j}p"] = parent
        for q, (a, b) in enumerate(probe[2 * j : 2 * j + 2]):
            bank[f"{j}o{q}"] = [[9999, a, b, -1, 0, 1]]
            bank[f"{j}g{q}"] = blank[: i + 1] + [[9999, a, b, i, old[i][0], 1]]
    visit = [
        list(map(int, r.split()))
        for r in (home / f"{task}-teach.txt").read_text().splitlines()
    ]
    # Evenly spaced discovery rows, no private evidence.
    rows = [visit[(2 * i + 1) * len(visit) // 512] for i in range(256)]
    raw, _ = batch(h, bank, "scores", [(r[2], r[3]) for r in rows])
    activations = []
    counts = Counter(tuple(t[1:3]) for t in old)
    grad = []
    scales = []
    for r, s in zip(rows, raw, strict=True):
        y = np.asarray(r[5::2], float)
        z = np.asarray(s.split()[1:], float).reshape(len(y), len(bank))
        prob = np.exp(z[:, 0] * 1e-6)
        grad.extend(y / y.sum() - prob / prob.sum())
        scales.extend([1.0 / len(y)] * len(y))
        vals = z[:, 1:] - z[:, 0:1]
        assert vals.min() >= 0 and vals.max() <= 8
        activations.append(vals - vals.mean(axis=0))
    x = np.concatenate(activations, axis=0).reshape(-1, 32, 5)
    merit = (np.asarray(grad) @ x.reshape(len(x), -1)) ** 2 / (
        (np.asarray(scales) @ x.reshape(len(x), -1) ** 2) + 192
    )
    merit = merit.reshape(32, 5)
    sample = x[:, :, 0]
    depth = []
    for row in old:
        depth.append(1 if row[3] < 0 else depth[row[3]] + 1)
    traits = np.column_stack(
        [
            [counts[tuple(old[i][1:3])] for i in pool],
            [depth[i] for i in pool],
            [abs(old[i][5]) for i in pool],
            (sample != 0).mean(axis=0),
            sample.std(axis=0),
            merit[:, 0],
            merit[:, 2] - merit[:, 1],
        ]
    )
    residual = sample.copy()
    order = []
    for _ in range(32):
        energy = (residual**2).sum(axis=0)
        energy[order] = -1
        i = int(energy.argmax())
        order.append(i)
        if energy[i] > 1e-10:
            u = residual[:, i].copy()
            residual -= np.outer(u, u @ residual / energy[i])
    return traits, merit[:, 4] - merit[:, 3], order


def rankings():
    t = cpu()
    practice = [feature_screen(h, h) for h in range(12)]
    cost = cpu() - t
    for h in range(12):
        t = cpu()
        pool, initial, probe = samples(h)
        x, _, order = feature_screen(h, 36 + h)
        train = [j for j in range(12) if j // 6 != h // 6]
        a = np.concatenate([practice[j][0] for j in train])
        b = np.concatenate([practice[j][1] for j in train])
        z = (a - a.mean(0)) / np.maximum(a.std(0), 1e-6)
        beta = np.linalg.solve(z.T @ z + 32 * np.eye(z.shape[1]), z.T @ (b - b.mean()))
        pred = (x - a.mean(0)) / np.maximum(a.std(0), 1e-6) @ beta + b.mean()
        rng = random.Random(68201001 + h)
        rnd = rng.sample(range(32), 32)

        def rank(v):
            return sorted(rnd, key=lambda j: -v[j])

        methods = dict(
            random=rnd,
            frequency=rank(x[:, 0]),
            immediate=rank(x[:, 5]),
            diversity=order,
            future=rank(pred),
            descendant=rank(x[:, 6]),
            temporary=rnd,
        )
        # Persist exact priority orders separately from floating point diagnostics.
        put(
            dest / f"order{h}.json",
            dict(pool=pool, initial=initial, probes=probe, train=train, orders=methods),
        )
        put(
            dest / f"descriptor{h}.json",
            dict(
                x=x.round(9).tolist(),
                practice=practice[h][0].round(9).tolist(),
                response=practice[h][1].round(9).tolist(),
                beta=beta.round(9).tolist(),
                pred=pred.round(9).tolist(),
            ),
        )
        if not (lab / f"r{h}.json").exists():
            put(lab / f"r{h}.json", cpu() - t)
        print("ranked", h, flush=True)
    if not (dest / "screen-cost.json").exists():
        put(
            dest / "screen-cost.json",
            dict(practice=cost, applied=[read(lab / f"r{i}.json") for i in range(12)]),
        )


if __name__ == "__main__":
    rankings()
