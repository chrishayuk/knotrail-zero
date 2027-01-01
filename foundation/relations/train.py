"""Frozen autonomous traces only. Cross-fit the intermediate computations by opening."""

from base import *
from check import signature
from audit8 import get as d
from direct import tokens, pairs, select, grade, compile_policy
from collections import Counter
import subprocess, hashlib
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import lsqr
import itertools


def fold(p):
    return int(hashlib.sha256(repr(signature(p[:6])).encode()).hexdigest(), 16) % 5


def data(h):
    sets = {}
    for wave in d(f"tape{h}"):
        for p, z, *_ in wave:
            sets.setdefault(signature(p), (p, z))
    return list(sets.values())


def vectorize(events, keep=16):
    n = Counter(t for row in events for t in row)
    ids = {t: i for i, t in enumerate(sorted(t for t in n if n[t] >= keep))}
    r = [0]
    ix = []
    for row in events:
        ix.extend(ids[t] for t in row if t in ids)
        r.append(len(ix))
    return list(ids), csr_matrix(
        (np.ones(len(ix)), ix, r), shape=(len(events), len(ids))
    )


def center(x, start):
    ys = x.copy()
    for a, b in zip(start, start[1:]):
        ys[a:b] -= np.mean(x[a:b], axis=0)
    return ys


def fit(h):
    pool = data(h)
    if Path("work/disagree/trace").exists():
        shallow = subprocess.check_output(
            ["work/disagree/trace"],
            text=True,
            input="".join("4 " + p + "\n" for p, z in pool),
        )
        low = [list(map(int, w.split()[:7])) for w in shallow.splitlines()]
        save(f"shallow{h}", low)
    low = get(f"shallow{h}")
    oldmoves = get(f"moves{h}")
    assert len(pool) == len(low) == len(oldmoves)
    events = []
    targets = []
    start = [0]
    positions = []
    folds = []
    for (p, v), z, a in zip(pool, low, oldmoves):
        k = fold(p)
        if k == 4:
            continue
        ids = [m for m in range(7) if v[m] != -3000]
        assert a in ids
        for m in ids:
            assert z[m] != -3000
            events.append(tokens(p, m))
            targets.append(
                [
                    np.clip(v[m] / 160, -1, 1),
                    float(v[m] >= 900),
                    float(v[m] <= -900),
                    np.clip(z[m] / 160, -1, 1),
                ]
            )
            folds.append(k)
        start.append(len(events))
        positions.append((a, ids, v))
    Y = center(np.array(targets), start)
    folds = np.array(folds)
    cross = np.zeros((len(Y), 7), dtype=np.int64)
    # Each training split selects its own dictionary and coefficients.
    for held in range(5):
        fit = folds != held
        keys, X = vectorize([r for i, r in enumerate(events) if fit[i]])
        tags = np.array([k[0] for k in keys])
        weights = []
        for channels, target in [
            ([0, 1, 2], 0),
            ([0, 1, 3, 4], 0),
            ([0, 1, 3, 4, 5], 0),
            ([0, 1, 3, 4, 5], 1),
            ([0, 1, 3, 4, 5], 2),
            ([0, 1, 3, 4, 5], 3),
        ]:
            active = np.isin(tags, channels)
            values = np.zeros(len(keys))
            values[active] = lsqr(
                X[:, active], Y[fit, target], damp=8, atol=1e-5, btol=1e-5, iter_lim=45
            )[0]
            weights.append(values)
        # Symmetric overlap kernel with a shrinkage penalty on rare witnesses.
        coef = (X.T @ Y[fit, 0]) / (np.asarray(X.sum(axis=0)).ravel() + 16)
        weights.insert(2, coef * np.isin(tags, [3, 4, 5]))
        W = np.rint(100000 * np.array(weights).T).astype(np.int64)
        if held < 4:
            ix = {k: i for i, k in enumerate(keys)}
            for i in np.flatnonzero(~fit):
                for k in events[i]:
                    if k in ix:
                        cross[i] += W[ix[k]]
    offers = []
    labels = []
    for (a, ids, v), j in zip(positions, start):
        scores = dict(zip(ids, cross[j : j + len(ids)]))
        for m in ids:
            if m == a:
                continue
            offers.append(scores[m] - scores[a])
            labels.append(float(v[m] > v[a]) - float(v[m] < v[a]))
    bins = (
        np.quantile(offers, [0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9], axis=0)
        .astype(int)
        .T.tolist()
    )
    ks = []
    for (a, ids, v), j in zip(positions, start):
        scores = dict(zip(ids, cross[j : j + len(ids)]))
        ks.extend(k for m, z, k in pairs(a, ids, scores, bins))
    pairkeys, M = vectorize(ks, 8)
    U = np.rint(lsqr(M, np.array(labels), damp=15, iter_lim=50)[0] * 100000).astype(int)
    g = dict(
        observations=[[list(k), w.tolist()] for k, w in zip(keys, W)],
        pairs=[[list(k), int(w)] for k, w in zip(pairkeys, U)],
        bins=bins,
        limits=[0] * 4,
    )
    view = compile_policy(g)
    review = []
    for (p, z), a in zip(pool, oldmoves):
        if fold(p) != 4:
            continue
        _, ps = grade(view, p, a, sum(1 << i for i, t in enumerate(z) if t != -3000))
        review.append((a, z, ps))
    trials = []
    for j in range(4):
        xs = [max(s[j] for m, s in ps) for a, z, ps in review]
        opts = []
        for q in [0, 0.25, 0.5, 0.75, 0.9, 0.95, 0.98, 1]:
            lim = max(0, int(np.quantile(xs, q)))
            choices = [(z[select(a, ps, [lim] * 4)[j]], z[a]) for a, z, ps in review]
            opts.append(
                [
                    sum(int(x > y) - int(x < y) for x, y in choices),
                    lim,
                    sum(x != y for x, y in choices),
                ]
            )
        g["limits"][j] = max(opts)[1]
        trials.append(opts)
    save(f"direct{h}", g)
    save(
        f"review{h}",
        dict(trials=trials, n=len(review), fit=len(positions), comparisons=len(labels)),
    )
    print(h, len(keys), len(pairkeys), list(map(max, trials)), flush=True)


if __name__ == "__main__":
    for h in range(6):
        fit(h)
