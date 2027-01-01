"""Learn three different decisions from paired self-play outcomes only."""

import csv
import io
import json
import hashlib
import sys
import math
from pathlib import Path
import numpy as np

lab = Path("work/iii")
out = Path("search-study/iii/records/think")
names = "ply permitted visits margin mean runner_delta max_delta recent direct_visits direct_delta top gap direct_regret unstable changed30 disagrees abs_mean abs_delta".split()


def save(name, text):
    p = out / name
    if p.exists():
        assert p.read_text() == text, name
    else:
        p.write_text(text)


def table(name, header, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(name, f.getvalue())


def read(k):
    lines = (lab / (k + ".train")).read_text().splitlines()
    ids = [r.split()[0] for r in lines]
    data = np.loadtxt(lines, usecols=range(1, 29))
    assert data.shape == (len(ids), 28) and np.isfinite(data).all()
    return ids, data[:, :5].astype(int), data[:, 5:10] / 12 + 0.5, data[:, 10:]


def export(reg):
    forest = []
    for item in reg.estimators_:
        t = item.tree_
        forest.append(
            [
                [
                    int(t.feature[j]),
                    float(t.threshold[j]),
                    int(t.children_left[j]),
                    int(t.children_right[j]),
                    float(t.value[j].item()),
                ]
                for j in range(t.node_count)
            ]
        )
    return forest


def predict(trees, x):
    def walk(tree, node, idx):
        j, c, left, r, val = tree[node]
        if j < 0:
            y[idx] += val
        else:
            m = x[idx, j] <= c
            walk(tree, left, idx[m])
            walk(tree, r, idx[~m])

    x = x.astype(np.float32).astype(float)
    y = np.zeros(len(x))
    for t in trees:
        walk(t, 0, np.arange(len(x)))
    return y / len(trees)


def quota(n):
    return round(732 * n / 6705)


def rank(v, k):
    shuffle = np.random.default_rng(135791).permutation(len(v))
    selected = np.zeros(len(v), bool)
    selected[np.lexsort((shuffle, -v))[:k]] = True
    return selected


def fit():
    import sklearn
    from sklearn.ensemble import ExtraTreesRegressor

    out.mkdir(parents=True, exist_ok=True)
    val, aa, yy, xx = read("validate")
    assert len(val) == 16000
    train = [read(h) for h in "abc"]
    rows = []
    models = {}
    for i, (history, inds) in enumerate(
        [("a", [0]), ("b", [1]), ("c", [2]), ("abc", [0, 1, 2])]
    ):
        a, y, x = (np.vstack([train[k][j] for k in inds]) for j in [1, 2, 3])
        for task, z in [
            ("benefit", y[:, 4] - y[:, 1]),
            ("change", a[:, 4] != a[:, 1]),
            ("trust", y[:, 0] - y[:, 1]),
            ("harm", y[:, 4] < y[:, 1]),
        ]:
            for depth in [4, 7] if history == "abc" else [7]:
                reg = ExtraTreesRegressor(
                    n_estimators=32,
                    max_depth=depth,
                    min_samples_leaf=48,
                    random_state=421040,
                    n_jobs=1,
                    max_features=0.85,
                )
                reg.fit(x, z.astype(float))
                trees = export(reg)
                pred = predict(trees, xx)
                assert np.max(np.abs(reg.predict(xx) - pred)) < 1e-10
                if task == "trust":
                    chosen = (pred > 0) & (aa[:, 0] != aa[:, 1])
                    gain = yy[:, 0] - yy[:, 1]
                else:
                    chosen = rank(pred, quota(len(val)))
                    gain = yy[:, 4] - yy[:, 1]
                diff = float(gain[chosen].sum())
                rows.append(
                    [
                        history,
                        task,
                        depth,
                        len(x),
                        sum(map(len, trees)),
                        sum(chosen),
                        int((aa[chosen, 4] != aa[chosen, 1]).sum()),
                        round(diff, 5),
                    ]
                )
                if history == "abc":
                    score = diff if task in ["benefit", "trust"] else float(depth)
                    if task not in models or score > models[task][0]:
                        models[task] = (score, depth, trees)
    table(
        "validation.csv",
        "history target depth boards nodes selected changed net_points",
        rows,
    )
    data = {task: trees for task, (_, d, trees) in models.items()}
    save("models.json", json.dumps(data, separators=(",", ":")) + "\n")
    save(
        "freeze.txt",
        f"numpy {np.__version__} sklearn {sklearn.__version__}\n"
        + " ".join(f"{t}={d}" for t, (_, d, _) in models.items())
        + "\n"
        + "".join(
            f"{hashlib.sha256((lab / (h + '.train')).read_bytes()).hexdigest()} {h}\n"
            for h in ["a", "b", "c", "validate"]
        )
        + hashlib.sha256((out / "models.json").read_bytes()).hexdigest()
        + " models.json\n",
    )
    save(
        "clock.model",
        "".join(
            f"{len(t)}\n" + "".join(" ".join(map(str, row)) + "\n" for row in t)
            for t in data["benefit"]
        ),
    )
    print((out / "freeze.txt").read_text())


def family(s):
    b = [""] * 7
    for i, a in enumerate(s[:6]):
        b[int(a)] += "ab"[i % 2]
    return tuple(min(b, b[::-1]))


def interval(ids, delta):
    m = delta.mean()
    g = {}
    for s, d in zip(ids, delta, strict=True):
        k = family(s)
        g[k] = g.get(k, 0) + d - m
    se = math.sqrt(len(g) / (len(g) - 1) * sum(v * v for v in g.values())) / len(ids)
    return [round(100 * v, 5) for v in (m, m - 1.96 * se, m + 1.96 * se)]


def assess():
    models = json.loads((out / "models.json").read_text())
    results = []
    breaks = []
    decisions = []
    for k in ["fresh", "shift", "exam"]:
        ids, a, y, x = read(k)
        n = len(ids)
        if k == "exam":
            r = json.loads(Path("work/crossover/pons.json").read_text())["positions"]
            assert len(r) == 6705
            for i, s in enumerate(r):
                assert ids[i] == s["moves"]
                z = np.sign(s["scores"])
                assert all(s["scores"][c] != -1000 for c in a[i])
                y[i] = (z[a[i]] == max(z)).astype(float)
            assert y[:, 1].sum() == 6129 and y[:, 4].sum() == 6256
        else:
            assert n == 16000
        pred = {task: predict(trees, x) for task, trees in models.items()}
        quota_n = quota(n)
        total = 100 * n + 900 * quota_n
        whole, fraction = divmod(total, n)
        assert whole == 198
        even = rank(np.zeros(n), fraction)
        equal = np.where(even, y[:, 3], y[:, 2])
        rng = np.random.default_rng(421050)
        serial = np.zeros(n, dtype=bool)
        # Fixed cutoff from validation, no access to this panel's ranks.
        valx = read("validate")[3]
        cutoff = np.sort(predict(models["benefit"], valx))[-quota(len(valx))]
        selected = {
            "anchor100": serial,
            "anchor1000": ~serial,
            "even": even,
            "random": rank(rng.random(n), quota_n),
            "unstable": rank(x[:, 13], quota_n),
            "change": rank(pred["change"], quota_n),
            "visit_gap": rank(-x[:, 3], quota_n),
            "benefit": rank(pred["benefit"], quota_n),
            "online": pred["benefit"] >= cutoff,
            "trust": (pred["trust"] > 0) & (a[:, 0] != a[:, 1]),
        }
        for name, m in selected.items():
            route = np.where(m, 0 if name == "trust" else 4, 1)
            if name == "even":
                route = 2 + even.astype(int)
            value = y[np.arange(n), route]
            spend = np.array([100, 100, 198, 199, 1000])[route].sum()
            if name not in ["anchor100", "anchor1000", "online", "trust"]:
                assert spend == total
            results.append(
                [
                    k,
                    name,
                    n,
                    int(spend),
                    int(sum(m)),
                    round(100 * value.mean(), 5),
                    *interval(ids, value - equal),
                    *interval(ids, value - y[:, 1]),
                ]
            )
            if name in ["benefit", "trust"]:
                decisions.append(
                    k + " " + name + " " + "".join("1" if v else "0" for v in m) + "\n"
                )
        # Future observations are used only below this boundary.
        for name, mask in [
            ("stable", x[:, 13] == 0),
            ("unstable", x[:, 13] == 1),
            ("learned", selected["benefit"]),
            ("harm", rank(pred["harm"], quota_n)),
            ("stable_risk", rank(np.where(x[:, 13] == 0, pred["harm"], -1), quota_n)),
            ("random", selected["random"]),
        ]:
            delta = y[mask, 4] - y[mask, 1]
            breaks.append(
                [
                    k,
                    name,
                    int(sum(mask)),
                    int(np.sum(a[mask, 1] != a[mask, 4])),
                    int(sum(delta > 0)),
                    int(sum(delta < 0)),
                    round(delta.sum(), 4),
                ]
            )
    table(
        "allocation.csv",
        "population method n total_sims selected pct vs_even lo hi vs_100 lo100 hi100",
        results,
    )
    table(
        "risk.csv", "population selection n changed improved damaged net_points", breaks
    )
    save("selected.txt", "".join(decisions))


if __name__ == "__main__":
    if "fit" in sys.argv:
        fit()
    if "assess" in sys.argv:
        assess()
