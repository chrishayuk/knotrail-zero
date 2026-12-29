"""Disposable fixed-vocabulary fits. Never copy the diagnostic policies into results."""

from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.optimize import minimize

from privileged_data import base, lab, save, seeds, split

reg = 1e-5


def data(stream):
    rows, _ = split()
    rows = [r for r in rows if not stream or r[0] == stream]
    n = len(rows)
    labels = dict(r.split() for r in (lab / "fit.txt").read_text().splitlines())
    binary = {
        seed: np.fromfile(f"work/investigate/binary-{seed}-4.bin", "<u8")
        for seed in seeds
    }
    truth = np.zeros((n, 7), int)
    visits = np.zeros((n, 7))
    estimates = np.zeros((n, 7), bool)
    seq = []
    for j, (seed, i, line) in enumerate(rows):
        _, s, _, *f = line.split()
        seq.append(s)
        truth[j] = ["XLDW".index(c) for c in labels[s]]
        legal = truth[j] > 0
        size = int(legal.sum())
        votes = list(map(int, f[size + 1 : 2 * size + 1]))
        assert sum(votes) == 511
        visits[j, legal] = np.array(votes) / 511
        # The previous study records only cross-class edges. When all
        # actions tie for acceptance the matrix is empty.
        edges = (int(binary[seed][i]) >> np.arange(49) & 1).reshape(7, 7).astype(bool)
        mask = edges.any(1) if edges.any() else legal
        assert np.array_equal(edges, mask[:, None] & (legal & ~mask)[None, :])
        estimates[j] = mask

    def mirror(x):
        return np.concatenate([x, x[:, ::-1]])

    return (
        seq + [s.translate(str.maketrans("0123456", "6543210")) for s in seq],
        mirror(truth),
        mirror(visits),
        mirror(estimates),
    )


def matrix(template, seq, legal, width):
    p = subprocess.run(
        ["target/release/examples/privileged_features", template],
        input=("\n".join(seq) + "\n").encode(),
        capture_output=True,
        check=True,
    )
    return (
        np.frombuffer(p.stdout, np.uint8).reshape(int(legal.sum()), width).astype(float)
    )


def objective(x, legal, chosen, visits, kind):
    n = len(legal)
    if kind in ("exact", "search"):
        r, a, b = np.where(chosen[:, :, None] & ((~chosen) & legal)[:, None, :])
        index = legal.cumsum().reshape(legal.shape) - 1
        i, j = index[r, a], index[r, b]
        weights = 1.0 / (n * np.bincount(r)[r])

    def evaluate(w):
        z = x @ w
        if kind in ("exact", "search"):
            slack = np.maximum(0.0, 1.0 - (z[i] - z[j]))
            g = slack * weights
            loss = 0.5 * (slack @ g)
            d = np.bincount(j, g, len(z)) - np.bincount(i, g, len(z))
        else:
            scores = np.full(legal.shape, -np.inf)
            scores[legal] = z

            def norm(y):
                m = y.max(1, keepdims=True)
                p = np.exp(y - m)
                total = p.sum(1, keepdims=True)
                return (m + np.log(total)).sum(), p / total

            val, p = norm(scores)
            if kind == "mass":
                benefit, t = norm(np.where(chosen, scores, -np.inf))
            else:
                assert kind == "visits"
                benefit, t = visits[legal] @ z, visits
            loss = (val - benefit) / n
            d = (p - t)[legal] / n
        return loss + 0.5 * reg * (w @ w), x.T @ d + reg * w

    return evaluate


def condition(x, legal):
    # A fixed linear change of coordinates approximates inverse curvature.
    # Both the objective and its stopping checks use original coordinates.
    ids = np.random.default_rng(9).choice(
        len(legal), min(5000, len(legal)), replace=False
    )
    idx = (legal.cumsum().reshape(legal.shape) - 1)[ids]
    z = x[idx]
    mask = legal[ids, :, None]
    z *= mask
    z -= mask * (z.sum(1, keepdims=True) / mask.sum(1, keepdims=True))
    z = z.reshape(-1, x.shape[1])
    vals, q = np.linalg.eigh(z.T @ z / len(z))
    return q / np.sqrt(np.maximum(vals, 0) + reg)


def optimize(fn, w0, P, kind):
    direction = np.random.default_rng(42).normal(size=len(w0))
    direction /= np.linalg.norm(direction)
    test = direction * 0.4
    h = 1e-5
    assert (
        abs(
            (fn(test + h * direction)[0] - fn(test - h * direction)[0]) / (2 * h)
            - fn(test)[1] @ direction
        )
        < 1e-6
    )

    def f(v):
        value, grad = fn(w0 + P @ v)
        return value, P.T @ grad

    res = minimize(
        f,
        np.zeros_like(w0),
        jac=True,
        method="L-BFGS-B",
        options=dict(ftol=1e-12, gtol=1e-8, maxiter=1500, maxcor=20),
    )
    w = w0 + P @ res.x
    loss, g = fn(w)
    bound = (g @ g) / (2 * reg)
    print(kind, res.nit, loss, np.linalg.norm(g), bound, flush=True)
    assert res.success and np.isfinite(w).all(), res.message
    if kind != "mass":
        assert bound < 1e-5
    return w, f"{res.nit},{loss:.10f},{np.linalg.norm(g):.4g}," + (
        f"{bound:.4g}" if kind != "mass" else ""
    )


def run(width, stream):
    path = (
        base
        if width == 480
        else Path(f"results/structure/structural-{stream or seeds[0]}.model")
    )
    bias, *terms = path.read_text().splitlines()
    assert len(terms) == width and bias == "bias 0.0"
    seq, y, visits, estimates = data(stream)
    legal = y > 0
    best = y == y.max(1, keepdims=True)
    x = matrix(path, seq, legal, width)
    print(width, stream, len(seq), x.shape, flush=True)
    P = condition(x, legal)
    initial = np.zeros(width)
    for kind in ["exact"] if stream else ["exact", "search", "visits", "mass"]:
        fn = objective(x, legal, estimates if kind == "search" else best, visits, kind)
        w, stats = optimize(fn, initial if kind == "mass" else np.zeros(width), P, kind)
        if kind == "exact":
            initial = w
        name = f"{kind}-{width}-{stream or 'pool'}"
        model = (
            bias
            + "\n"
            + "".join(
                f"move-term {float(v)!r} {t.split(' ', 2)[2]}\n"
                for v, t in zip(w, terms, strict=True)
            )
        )
        save(lab / (name + ".diagnostic"), model)
        save(lab / (name + ".csv"), f"{name},{len(seq) // 2},{stats}\n")


if __name__ == "__main__":
    run(*map(int, sys.argv[1:]))
