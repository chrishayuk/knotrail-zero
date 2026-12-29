"""Fit diagnostics on the 618 selected occurrences. No fitted weights are persisted."""

import csv
import subprocess
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.optimize import minimize
from structure_pairs import cap
from structure_diagnose import lines

root = Path("results/objectives")
regularizer = 1e-5
indices = np.arange(618)


def evidence():
    requested = [
        (seed, k)
        for row in lines("theory.txt")
        for seed, s, t, *_ in [row.split()]
        for k in [s, t]
    ]
    labels = dict(r.split() for r in lines("conflict-labels.txt"))
    found = {}
    for seed in range(301001, 301004):
        path = Path(f"work/zero-iii/path-{seed}.txt")
        values = Path(f"work/objectives/q-{seed}.txt")
        for r, q in zip(
            path.read_text().splitlines(), values.read_text().splitlines(), strict=True
        ):
            game, s, _, *row = r.split()
            if int(game) >= 1024:
                break
            if s not in labels:
                continue
            a, *scores = q.split()
            assert a == s
            n = len(scores)
            found.setdefault(
                (str(seed), s),
                (
                    int(row[n]),
                    list(map(int, row[n + 1 : 2 * n + 1])),
                    list(map(float, scores)),
                ),
            )
    visits = np.zeros((618, 7))
    action = np.full_like(visits, -np.inf)
    exact = np.full_like(visits, -np.inf)
    teacher = np.zeros_like(visits)
    seq = []
    for i, (seed, s) in enumerate(requested):
        y, v, q = found[seed, s]
        legal = [j for j, c in enumerate(labels[s]) if c != "X"]
        visits[i, legal] = np.asarray(v) / 511.0
        action[i, legal] = q
        exact[i, legal] = ["LDW".index(labels[s][j]) - 1 for j in legal]
        teacher[i, y] = 1
        assert visits[i, y] == visits[i].max() and sum(v) == 511
        seq.append(s)
    return seq, visits, teacher, action, exact


def hard(x):
    return np.eye(7)[x.argmax(axis=1)]


def distribution(x):
    return x / x.sum(1, keepdims=True)


def matrix(seq, path, legal):
    ptr = [0]
    ids = []
    n = len(path.read_text().splitlines()) - 1
    for i, v in enumerate(cap["features"](seq, path)):
        assert list(v) == np.flatnonzero(legal[i]).tolist()
        for j in range(7):
            bits = v.get(j, 0)
            while bits:
                low = bits & -bits
                ids.append(low.bit_length() - 1)
                bits -= low
            ptr.append(len(ids))
    return csr_matrix((np.ones(len(ids)), ids, ptr), shape=(618 * 7, n))


def optimum(features, legal, kind, t):
    # For CE t is a probability distribution. For ordering it is a best-action mask.
    if kind == "order":
        i, a, b = np.where((t > 0)[:, :, None] & ((t == 0) & legal)[:, None, :])
        counts = np.bincount(i, minlength=618)
        weight = 1 / (618 * counts[i])
        diff = features[7 * i + a] - features[7 * i + b]

    def fun(w):
        if kind == "order":
            slack = np.maximum(0, 1 - diff @ w)
            loss = 0.5 * weight @ (slack * slack)
            grad = -(diff.T @ (weight * slack))
        else:
            score = (features @ w).reshape(-1, 7)
            if kind in ("ce", "masked"):
                score[~legal] = -np.inf
                m = score.max(1, keepdims=True)
                p = np.exp(score - m)
                normal = p.sum(1, keepdims=True)
                score[~legal] = 0
                active = t.sum(1, keepdims=True) > 0
                loss = (
                    (np.log(normal) + m - (score * t).sum(1, keepdims=True)) * active
                ).mean()
                d = (p / normal - t) * active
            else:
                size = legal.sum(1, keepdims=True)
                residual = np.where(legal, score - 4 * t, 0.0)
                d = np.where(
                    legal, residual - residual.sum(1, keepdims=True) / size, 0.0
                )
                loss = 0.5 * ((d * d).sum(1) / size[:, 0]).mean()
                d /= size
            grad = features.T @ d.ravel() / len(t)
        return loss + regularizer * 0.5 * (w @ w), grad + regularizer * w

    start = np.zeros(features.shape[1])
    probe = np.random.default_rng(17).normal(0, 0.03, size=len(start))
    d = probe / np.linalg.norm(probe)
    assert (
        abs(
            (fun(probe + 1e-6 * d)[0] - fun(probe - 1e-6 * d)[0]) / 2e-6
            - fun(probe)[1] @ d
        )
        < 1e-6
    )
    res = minimize(
        fun,
        start,
        jac=True,
        method="L-BFGS-B",
        options={"ftol": 1e-14, "gtol": 1e-10, "maxiter": 6000, "maxcor": 20},
    )
    loss, g = fun(res.x)
    gap = (g @ g) / (2 * regularizer)
    assert gap < 1e-5, (kind, res.message, gap)
    z = (features @ res.x).reshape(-1, 7)
    z[~legal] = -np.inf
    return z.argmax(axis=1), loss, gap


def main():
    seq, visits, one, q, truth = evidence()
    legal = np.isfinite(truth)
    consequential = np.where(legal, truth, 2).min(1) < truth.max(1)
    assert consequential.sum() == 274
    good = truth == truth.max(1, keepdims=True)
    approx = q >= q.max(1, keepdims=True) - 0.10
    preference = one.argmax(axis=1)
    targets = {
        "visits": visits,
        "teacher": one,
        "reply": hard(q),
        "reply_set": distribution(approx),
        "exact": hard(truth),
        "exact_set": distribution(good),
    }
    batch = "".join(
        name
        + "\n"
        + "".join(
            s + " " + " ".join(map(str, values[ok])) + "\n"
            for s, values, ok in zip(seq, t, legal, strict=True)
        )
        for name, t in targets.items()
    )
    with (root / "evidence.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            "scope n teacher_optimal reply_optimal acceptable_contains_optimum acceptable_only_optima exact_match".split()
        )
        for group, mask in [
            ("all", np.ones(618, bool)),
            ("consequential", consequential),
        ]:
            out.writerow(
                [
                    group,
                    mask.sum(),
                    *[
                        int((mask & v).sum())
                        for v in (
                            good[indices, preference],
                            good[indices, q.argmax(1)],
                            (good & approx).any(1),
                            (good | ~approx).all(1),
                            (good == approx).all(1),
                        )
                    ],
                ]
            )
    with (root / "diagnostic.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            "vocabulary evidence objective fit correct consequential imitation both_optimal loss gap_bound".split()
        )
        for name in ["direct", *[f"structural-{s}" for s in range(301001, 301004)]]:
            path = (
                Path("results/championship/direct.model")
                if name == "direct"
                else Path("results/structure", name + ".model")
            )
            features = matrix(seq, path, legal)

            def record(target, kind, fit, y, loss, gap=""):
                assert legal[indices, y].all()
                right = good[indices, y]
                out.writerow(
                    [
                        name,
                        target,
                        kind,
                        fit,
                        right.sum(),
                        (right & consequential).sum(),
                        (y == preference).sum(),
                        right.reshape(-1, 2).all(1).sum(),
                        f"{loss:.10f}",
                        gap,
                    ]
                )
                f.flush()

            current = subprocess.check_output(
                ["target/release/examples/objective_diagnostic", str(path)],
                input=batch,
                text=True,
            )
            adam = {}
            for row in current.splitlines():
                target, mode, loss, seq0 = row.split()
                record(target, "ce", mode, np.array(list(map(int, seq0))), float(loss))
                if mode == "adam":
                    adam[target] = float(loss)
            assert set(adam) == set(targets)
            for kind, tests in [
                ("ce", targets),
                ("order", {"exact_set": good, "reply_set": approx}),
                ("value", {"exact": truth, "reply": q}),
            ]:
                for target, t in tests.items():
                    y, loss, gap = optimum(features, legal, kind, t)
                    if kind == "ce":
                        assert loss <= adam[target] + gap
                    print(name, target, kind, good[indices, y].sum(), gap, flush=True)
                    record(target, kind, "optimum", y, loss, f"{gap:.3g}")


if __name__ == "__main__":
    main()
