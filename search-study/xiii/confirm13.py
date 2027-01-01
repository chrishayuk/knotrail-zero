"""Locked third-panel test and side-by-side feature removal."""

import subprocess, random
from statistics import mean
import numpy as np
from learn13 import (
    work,
    out,
    previous,
    cpu,
    read,
    put,
    fit,
    receipt,
    trace,
    predict,
    pairs,
    names,
)
from test13 import check_lock, test
from audit12 import canonical, truth
from xii import exclude
from results13 import board, stats, ci

views = {
    "ranks": (slice(22), 3),
    "local": (slice(22, None), 3),
    "stump": (slice(None), 1),
}


def controls():
    models = []
    for i in range(3):
        rows = read(previous / f"c-train{i}.gz")["rows"]
        X = np.array([s[0] for s in trace("c", work / "fixed", rows)])
        v = np.array([r[-1] for r in rows]).reshape(-1, 6, 2)
        delta = (v[:, :, 1] - v[:, :, 0]) / 2
        y = (delta[:, :2].mean(axis=1) + delta[:, 2:].mean(axis=1)) / 2
        idx = np.random.default_rng(174000 + i).integers(0, len(y), size=(12, len(y)))
        models.append(
            {
                key: [fit(X[ix, sl], y[ix], depth=dep) for ix in idx]
                for key, (sl, dep) in views.items()
            }
        )
    put(out / "c-controls.gz", models)
    return models


def fresh():
    seen = {canonical("c", *r) for r in exclude("c")}
    for i in range(3):
        seen.update(map(tuple, read(previous / f"c-train{i}.gz")["visited"]))
    for d, ks in [
        (previous, ["roots", "games", "challenge"]),
        (previous / "replication", ["roots", "games"]),
    ]:
        for k in ks:
            seen.update(canonical("c", *r[:2]) for r in read(d / f"c-{k}.gz"))
    for i in range(2):
        for group in read(out / f"c-{i}-input.gz").values():
            seen.update(canonical("c", *r[:2]) for r in group)
    data = {}
    block = work / "exclude-c"
    for j, (kind, n) in enumerate(
        [("roots", 16384), ("games", 8192), ("challenge", 2048)]
    ):
        block.write_text(pairs(sorted(seen)))
        raw = subprocess.check_output(
            [
                work / "c/run",
                kind,
                "-",
                str(175000000 + j),
                str(n),
                block,
                work / "visited",
            ],
            text=True,
        )
        rows = []
        for line in raw.splitlines():
            a, b, path, *_ = line.split()
            k = canonical("c", int(a), int(b))
            assert k not in seen
            seen.add(k)
            rows.append([int(a), int(b), path])
        assert len(rows) == n
        data[kind] = rows
    put(out / "c-2-input.gz", data)
    return data


def ablate(ch, models):
    traces = ch["trace"]
    z = [(r[2][1] - r[1][1]) / 2 for r in ch["proof"]]
    n = len(z)
    a = list(range(n))
    random.Random(175000003).shuffle(a)
    choices = {"expanded": [r[2][7] for r in traces]}
    for key, (sl, _) in views.items():
        choices[key] = [mean(predict(m[key], x[0][sl]) for m in models) for x in traces]
    result = {}
    vals = {}
    for k, score in choices.items():
        perm = sorted(a, key=lambda j: -score[j])
        result[k] = stats(z, set(perm[: n // 2]))
        rng = np.random.default_rng(175000004)
        ranks = np.argsort(perm)
        yy = np.array(z)
        v = []
        for _ in range(40):
            idx = rng.integers(0, n, size=(100, n))
            top = np.partition(ranks[idx], n // 2 - 1, axis=1)[:, : n // 2]
            v.extend(100 * (yy[perm][top].sum(axis=1) - yy[idx].sum(axis=1) * 0.5) / n)
        vals[k] = np.array(v)
        result[k]["interval"] = np.quantile(v, [0.025, 0.975]).tolist()
        result[k]["expanded_minus_this"] = np.quantile(
            vals["expanded"] - vals[k], [0.025, 0.975]
        ).tolist()
    return result


def main():
    start = cpu()
    check_lock()
    models = controls()
    rows = fresh()
    receipt("confirmation-setup", cpu() - start)
    test("c", 2)
    start = cpu()
    data = read(out / "c-2-out.gz")
    ch = data["challenge"]
    roots = data["roots"]["proof"]
    for row, r in zip(rows["challenge"], ch["proof"], strict=True):
        y = truth("c", row)
        assert max(y.values()) == r[0] and all(y[m] == v for m, v, _ in r[1:])
    results = dict(
        ranking=ablate(ch, models), challenge=board(ch)["diagnosis"], policies={}
    )
    for j, key in enumerate(names):
        value = [r[j + 1][2] - r[1][2] for r in roots]
        diff = [100 * (r[j + 1][2] - r[4][2]) for r in roots]
        score = ci([25 * r[j] for r in data["games"]])
        net = ci([100 * v for v in value])
        initial = sum(r[1][2] for r in roots)
        results["policies"][key] = dict(
            initial=initial,
            added=value.count(1),
            lost=value.count(-1),
            net=net,
            score=score,
            vs_half=ci([25 * (r[j] - r[3]) for r in data["games"]]),
            net_vs_half=ci(diff),
            passed=score[1] > 50 and net[1] > 0 and value.count(-1) * 200 <= initial,
        )
    put(out / "confirmation.json", results)
    print(
        results["ranking"],
        results["policies"]["expanded"],
        results["challenge"]["expanded"],
    )
    receipt("confirmation-analysis", cpu() - start)


if __name__ == "__main__":
    main()
