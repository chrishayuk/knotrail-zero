"""First-action effects and fixed-policy consequences stay separate."""

import random
from statistics import mean, stdev
import numpy as np
from learn13 import read, out, put, names


def ci(xs):
    a = mean(xs)
    width = 1.9623 * stdev(xs) / len(xs) ** 0.5
    return [round(y, 5) for y in (a, a - width, a + width)]


def stats(z, keep):
    k = len(keep)
    n = len(z)
    b = {i for i, v in enumerate(z) if v > 0}
    h = {i for i, v in enumerate(z) if v < 0}
    d = sum(z[i] for i in keep)
    return dict(
        k=k,
        benefits=len(b),
        harms=len(h),
        retained=len(b & keep),
        prevented=len(h - keep),
        value=d,
        uniform=k * mean(z),
        uplift=100 * (d - k * mean(z)) / n,
        best=sum(sorted(z, reverse=True)[:k]),
    )


def ranked(data, seed):
    z = [(r[2][1] - r[1][1]) / 2 for r in data["proof"]]
    n = len(z)
    assert n == 512
    order = list(range(n))
    random.Random(seed).shuffle(order)
    yy = np.array(z)
    # Each bootstrap draw resamples rows. Sort by preassigned rank then take first half.
    samples = np.random.default_rng(seed).integers(0, n, (4000, n))
    baseline = yy[samples].sum(axis=1) * 0.5
    results = {}
    for key, col in [
        ("margin", 5),
        ("groups", 6),
        ("expanded", 7),
        ("transfer", 8),
        ("rep0", 16),
        ("rep1", 17),
        ("rep2", 18),
        ("breakpoint", -1),
    ]:
        perm = sorted(
            order,
            key=lambda i: (
                -data["trace"][i][2][col] if col >= 0 else data["trace"][i][0][5]
            ),
        )
        keep = set(perm[: n // 2])
        val = stats(z, keep)
        ranks = np.argsort(perm)
        v = yy[perm][np.partition(ranks[samples], n // 2 - 1, axis=1)[:, : n // 2]].sum(
            axis=1
        )
        val["interval"] = np.quantile(100 * (v - baseline) / n, [0.025, 0.975]).tolist()
        val["order"] = perm
        results[key] = val
    return dict(
        rank=results,
        delta=z,
        oracle=[stats(z, set(order[:k]))["best"] for k in range(n + 1)],
    )


def board(v):
    indices = [i for i, r in enumerate(v["proof"]) if r[1][0] != r[2][0]]
    changes = [(v["proof"][i][2][1] - v["proof"][i][1][1]) / 2 for i in indices]
    active = [
        i
        for i, (_, _, _, *s) in enumerate(v["trace"])
        if any(x != y for m, x, y, c in s)
    ]
    assert set(active) >= set(indices)
    table = {}
    for j, name in enumerate(names):
        accepted = set()
        third = 0
        change = 0
        for k, i in enumerate(indices):
            r = v["proof"][i]
            choice = r[1 + j]
            if choice[0] == r[2][0]:
                accepted.add(k)
            elif choice[0] != r[1][0]:
                third += 1
            change += (choice[1] - r[1][1]) / 2
        d = stats(changes, accepted)
        d.update(third=third, actual=change)
        table[name] = d
    unresolved = [i for i in indices if v["trace"][i][2][9] == 0]
    return dict(
        activated=active, changed=indices, abstained=unresolved, diagnosis=table
    )


def examine(g, i):
    data = read(out / f"{g}-{i}-out.gz")
    ch = data["challenge"]
    root = data["roots"]
    s = ranked(ch, 171000 + 100 * ord(g) + i)
    for group in ["challenge", "roots"]:
        s[group] = board(data[group])

    def wins(j):
        return {k for k, v in enumerate(root["proof"]) if v[j + 1][2]}

    entry = wins(0)
    full = wins(1)
    gain = full - entry
    damage = entry - full
    summary = {}
    for j, name in enumerate(names):
        w = wins(j)
        lost = entry - w
        acq = w - entry
        direct = ci([25 * row[j] for row in data["games"]])
        ok = len(acq) > len(lost) and direct[1] > 50
        summary[name] = dict(
            added=sorted(acq),
            lost=sorted(lost),
            retained=len(acq & gain),
            prevented=len(damage - lost),
            collateral=len(lost - damage),
            novel=len(acq - gain),
            initial=len(entry),
            score=direct,
            diff_full=ci([25 * (r[j] - r[1]) for r in data["games"]]),
            diff_half=ci([25 * (r[j] - r[3]) for r in data["games"]]),
            strict=ok and not lost,
            controlled=ok and 200 * len(lost) <= len(entry),
        )
    s["policies"] = summary
    for name, prefix in [("expanded", "coin"), ("selective", "rate")]:
        s[name + "_random"] = ci(
            [
                25
                * (
                    r[names.index(name)]
                    - mean(r[names.index(prefix + str(k))] for k in range(4))
                )
                for r in data["games"]
            ]
        )
    put(out / f"{g}-{i}-analysis.gz", s)
    a = s["rank"]["expanded"]
    print(
        g,
        i,
        "activated,changed",
        len(s["roots"]["activated"]),
        len(s["roots"]["changed"]),
        "rank",
        a["retained"],
        a["benefits"],
        a["prevented"],
        a["harms"],
        round(a["uplift"], 2),
        np.round(a["interval"], 2),
        "upper",
        a["best"],
        flush=True,
    )
    return s


def sequence():
    records = []
    for h in range(3):
        s = read(out / f"series-{h}.gz")
        for i, q in enumerate(s["tests"]):

            def won(j):
                return {k for k, v in enumerate(q["roots"]) if v[j + 1][2]}

            base = won(0)
            for j, m in enumerate(["all", "positive", "selective"]):
                last = ever = base
                path = []
                streak = 0
                for k in range(10):
                    n = 1 + 10 * j + k
                    w = won(n)
                    gained = w - last
                    lost = last - w
                    streak = streak + 1 if gained and not lost else 0
                    path.append(
                        dict(
                            step=k + 1,
                            run=streak,
                            new=sorted(w - ever),
                            recovered=sorted(gained & ever),
                            lost=sorted(lost),
                            added=len(w - base),
                            missing=len(base - w),
                            score=ci([25 * v[n] for v in q["games"]]),
                        )
                    )
                    last = w
                    ever = ever | w
                records.append(dict(h=h, i=i, m=m, initial=len(base), path=path))
    put(out / "sequences.json", records)
    for m in ["all", "positive", "selective"]:
        t = [d["path"] for d in records if d["m"] == m]
        print(
            m,
            "strict steps",
            sum(k["run"] > 0 for p in t for k in p),
            "longest",
            max(k["run"] for p in t for k in p),
            "final added lost",
            sum(p[-1]["added"] for p in t),
            sum(p[-1]["missing"] for p in t),
            "score",
            mean(p[-1]["score"][0] for p in t),
        )


if __name__ == "__main__":
    for g in "oc":
        for i in range(2):
            examine(g, i)
    sequence()
