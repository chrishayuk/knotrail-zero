"""Paired measurements. History estimates are conditional on shared earlier platform."""

from pathlib import Path
import json
import gzip
import statistics
import math

p = Path(__file__).resolve().parent
out = p / "results"


def load(f):
    b = (out / f).read_bytes()
    return json.loads(gzip.decompress(b) if f.endswith(".gz") else b)


def interval(x, scale=1):
    n = len(x)
    t = {
        6: 2.5705818366,
        18: 2.10981558,
        24: 2.06865761,
        48: 2.01174051,
        8: 2.36462425,
        16: 2.13144955,
        36: 2.03010793,
        12: 2.20098516,
        128: 1.97882,
        1024: 1.96228,
    }.get(n, 1.96)
    mean = statistics.mean(x) * scale
    width = statistics.stdev(x) * scale * t / math.sqrt(n)
    return [round(v, 6) for v in [mean, mean - width, mean + width]]


def pred(k, fresh=False):
    d = load(("confirm/" if fresh else "") + f"pred-{k}.gz")
    sims = 1024 if k < (18 if fresh else 6) else 512
    assert all(r[0] in range(48, 64) for r in d["rows"])
    groups = [[r for r in d["rows"] if r[0] == g] for g in range(48, 64)]
    return {
        m: (
            [sum(q[1][i] for q in a) / len(a) / (sims - 1) for a in groups],
            [sum(q[2][i] for q in a) / len(a) / 1e7 for a in groups],
        )
        for i, m in enumerate(d["names"])
    }


def check(k, fresh=False, folder=""):
    d = load(("confirm/" if fresh else folder) + f"proof-{k}.gz")
    assert len(d["rows"]) == 1024
    truth = [dict(zip(a[::2], a[1::2])) for a, r in d["rows"]]
    return {
        m: (
            [
                int(t[r[2 * i]] == max(t.values()))
                for t, (a, r) in zip(truth, d["rows"])
            ],
            [int(r[2 * i + 1] == 1) for a, r in d["rows"]],
            [r[2 * i] for a, r in d["rows"]],
        )
        for i, m in enumerate(d["names"])
    }


def compare(results, x, y, mode, scale=100):
    delta = [
        scale * (statistics.mean(d[x][mode]) - statistics.mean(d[y][mode]))
        for d in results
    ]
    return [interval(delta[:6]), interval(delta[6:])]


if __name__ == "__main__":
    a = [pred(k) for k in range(12)]
    b = [check(k) for k in range(12)]
    for x, y in [
        ("P.2", "A.2"),
        ("P.2", "random.2"),
        ("P.2", "single.2"),
        ("P.2", "S.2"),
        ("C.2", "B.2"),
        ("P.10", "A.10"),
        ("C.10", "B.10"),
        ("D.10", "ungated.10"),
        ("D.10", "B.10"),
        ("P.10", "S.10"),
        ("D.10", "D-all"),
    ]:
        print(x, y, "share", compare(a, x, y, 0), "wins", compare(b, x, y, 1, 1))
    print(
        "P.2-A.2 share by fit",
        [
            round(
                100 * (statistics.mean(d["P.2"][0]) - statistics.mean(d["A.2"][0])), 3
            )
            for d in a
        ],
    )
