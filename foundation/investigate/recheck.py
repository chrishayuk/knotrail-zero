"""Fresh replication. Exact expected paired random order, conditional on each pool."""

from games import g, out, work, old, excluded, prev, panel, query
from policy import seal, public, events, exposed, predict, indices, decision, uniform
from foundation.investigate.measure import score, bounds
import numpy as np
from functools import lru_cache
from itertools import permutations
from collections import Counter
import sys


def extra_roots():
    used = excluded()
    for name in ["exam0", "exam1", "test0", "test1"] + [
        f"teach{h}" for h in range(6, 24)
    ]:
        for r, _ in g.load(old / f"{name}.gz"):
            g.mark(used, bytes.fromhex(r), True)
    for kind, ids in [
        ("discovery", range(8)),
        ("private", range(8)),
        ("exam", (8, 9)),
        ("confirm", range(2)),
        ("cross", range(2)),
    ]:
        for i in ids:
            for r, _, _ in prev(kind, i):
                g.mark(used, bytes.fromhex(r), True)
    for h in range(10):
        for r, _, _ in panel(h):
            g.mark(used, bytes.fromhex(r), True)
    for i in range(4):
        seed = 7873100 + i
        rng = g.Random(seed)
        yield (
            i + 10,
            0 if i < 2 else 2,
            [
                (bytes(g.fresh(rng, used, 8 + 8 * (j % 2))[0]).hex(), seed * 1000 + j)
                for j in range(128)
            ],
        )


def generate():
    from games import build

    assert build() == g.load(out / "native.json")
    for i, opp, starts in extra_roots():
        rows = []
        for offset in range(0, len(starts), 8):
            roots = starts[offset : offset + 8]
            name = work / f"recheck{i}-{offset}.gz"
            if not name.exists():
                batch = query(opp, roots)
                g.write(name, [g.digest(batch), batch])
            key, batch = g.load(name)
            assert (
                g.digest(batch) == key and [(r, seed) for r, seed, _ in batch] == roots
            )
            rows += batch
        g.write(out / f"panel{i}.gz", rows)
        print(i, flush=True)


@lru_cache(None)
def frequencies(n):
    # Shared items at the front in both arms, unique items appended in each.
    count = Counter()
    for p in permutations(range(8 - n)):
        a = tuple(sorted([k for k in p if k < 4][:2]))
        b = tuple(sorted([k if k < n else k - 4 + n for k in p if k < n or k >= 4][:2]))
        count[a, b] += 1
    return {pair: v / sum(count.values()) for pair, v in count.items()}


def paired(z):
    a, b = z[4]
    same = sorted(set(a["pool"]) & set(b["pool"]))
    aa, bb = (
        [
            arm["probe"][arm["pool"].index(p)][1]
            for p in same + sorted(set(arm["pool"]) - set(same))
        ]
        for arm in (a, b)
    )
    return sum(
        prob
        for ((i, j), (k, p)), prob in frequencies(len(same)).items()
        if aa[i] + aa[j] < bb[k] + bb[p]
    )


def diagnose(games, inputs, grants):
    rows = list(events(games))
    w = np.array([paired(z) for *_, z in rows])
    ind = np.array([uniform(e) for e in inputs])
    rr = np.array([decision(e, (0, 0), (1, 1))[0] for e in inputs])
    actual = []
    for h, output in enumerate(grants):
        a, b = g.load(out / f"learner{h}.json")["parent"]["fixed"]
        series = []
        for e, (k, _) in zip(inputs, output["context"], strict=True):
            f = indices(e, a)
            series.append(decision(e, f, indices(e, k or b, f))[0])
        actual.append(series)
    group = [j // 16 for j, *_ in rows]
    contrasts = {}
    for i, name in enumerate(["natural", "disjoint"]):
        dy = np.array(
            [(z[4][1]["test"][i][1] - z[4][0]["test"][i][1]) / 2 for *_, z in rows]
        )
        tests = dict(
            paired_minus_independent=[w - ind] * 6,
            rr_minus_paired=[rr - w] * 6,
            learned_minus_paired=np.array(actual) - w,
        )
        contrasts[name] = {
            k: bounds([np.bincount(group, weights=d * dy) * 100 / 32 for d in vals])
            for k, vals in tests.items()
        }
    return contrasts


def reproduce(fresh):
    assert seal() == g.load(out / "freeze.json")
    if fresh:
        generate()
    for i in [6, 10]:
        games = sum([panel(k) for k in range(i, i + 4)], [])
        read = "examread" if i == 6 else "freshread"
        path = out / ("grants.gz" if i == 6 else "fresh-grants.gz")
        values = (
            public(games, read) if fresh and i == 10 else g.load(out / (read + ".gz"))
        )
        inputs = list(exposed(games, values))
        if fresh and i == 10:
            grants = []
            for h in range(6):
                m = g.load(out / f"learner{h}.json")
                rec = {
                    k: predict(m[k], m["parent"], inputs)
                    for k in ["order", "pool", "context", "direct"]
                }
                assert all(r == m["nomination"] for r in rec["order"])
                grants.append(rec)
            g.write(path, grants)
        grants = g.load(path)
        if i == 10:
            for s, name in enumerate(["natural", "disjoint"]):
                result = score(games, grants, inputs, s)
                g.write(out / ("fresh-" + name + ".json"), result)
                print(
                    name,
                    result["methods"]["learned"]["vs_random"]["batches"],
                    result["methods"]["learned"]["gain"]["batches"],
                )
        g.write(out / f"alignment{i}.json", diagnose(games, inputs, grants))


if __name__ == "__main__":
    reproduce("--run" in sys.argv)
