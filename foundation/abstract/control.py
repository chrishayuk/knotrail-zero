"""Post-freeze bank controls. Only the following statistic uses grades."""

from archive import *
from bindings import Matcher, incidence, rows
from induce import shape
from itertools import product
from random import Random
import time, statistics


def universe():
    sig = set()
    for n in [3, 5]:
        for v in product(range(n), repeat=n):
            if list(v) != shape(v):
                continue
            for k in [1, 2] if v[-2] == v[-1] else [0]:
                sig.add((k, v))
    return sorted(sig)


def reduce(r):
    kind, v = r
    return (kind, len(v), len(set(v)))


def offers(lib="work/abstract/roles.lib"):
    ps = read("roots")
    allrows = universe()
    c = read("learn")["clauses"]
    full = incidence(c)
    assert len(full) == 69

    def mk(pairs):
        return dict(clauses=c, patterns=[[0, t, list(v), [], [], -1] for t, v in pairs])

    def measure(m):
        from cases import execute

        y = read("abstract_grades")
        ds = read("actions0")
        matches = []
        for i, p in enumerate(ps):
            hits = m(p)[0]
            if hits:
                matches.append(i)
                assert y[i][hits[0][3]] == 1
                if y[i][ds[i][0]] != 1:
                    execute(p, hits[0])
        return matches

    whole = Matcher(mk(allrows), lib=lib)
    out = dict(all=measure(whole), full_size=len(whole.rows), builds=[])
    for h in range(6):
        g = read(f"joined{h}")
        random = Random(4982 + h)
        stock = list(allrows)
        selected = []
        for b, t, v, *_ in g["patterns"]:
            if b:
                continue
            r = random.choice([z for z in stock if reduce(z) == reduce((t, v))])
            selected.append(r)
            stock.remove(r)
        pool = Matcher(mk(selected), lib=lib)
        assert len(pool.rows) == sum(1 for z in rows(g) if z[2] == -1)
        observed = [
            i
            for i, (_, v, hits) in enumerate(read(f"actions{h}"))
            if hits and hits[0] and hits[0][0][2] < 0
        ]
        rand = measure(pool)
        assert set(rand + observed) <= set(out["all"])
        out["builds"].append(dict(observed=observed, random=rand, n=len(pool.rows)))
        print(h, len(observed), len(rand), len(out["all"]), flush=True)
    record("controls", out)


def count(y):
    d = read("controls")
    baseline = [r[0] for r in read("actions0")]

    def gains(ids):
        return sum(y[i][baseline[i]] != 1 for i in ids)

    return dict(
        complete=gains(d["all"]),
        learned=[gains(t["observed"]) for t in d["builds"]],
        random=[gains(t["random"]) for t in d["builds"]],
    )


if __name__ == "__main__":
    offers()
