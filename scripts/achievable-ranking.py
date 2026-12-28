"""Descriptive paired uncertainty for same-board choices. No new fits or draws.

Resample complete panels to preserve the shared roots across comparisons and
histories. Enumerate all multisets of eight panels with multinomial weights.
"""
from collections import Counter
from itertools import combinations_with_replacement
from math import factorial, prod
from pathlib import Path

directory = Path(__file__).resolve().parents[1] / "results/achievable"
panels = range(8)
seeds = [101, 102, 103, 1, 2, 3]
methods = ["game", "portfolio", "execution", "gap", "simple"]
table = {}
for panel in panels:
    for row in (directory / f"estimates-{panel}.txt").read_text().splitlines()[1:]:
        seed, cohort, target, method, _, _, _, better, tied, worse, *_ = row.split()
        if cohort == "root":
            a, b, c = map(int, [better, tied, worse])
            table[panel, int(seed), target, method] = 2*a + b, a + b + c

samples = []
for indices in combinations_with_replacement(panels, 8):
    count = factorial(8) // prod(factorial(n) for n in Counter(indices).values())
    samples.append((indices, count))
assert sum(n for _, n in samples) == 8**8


def bounds(success, totals):
    values = Counter()
    for ids, n in samples:
        denom = sum(totals[i] for i in ids)
        assert denom > 0
        values[50 * sum(success[i] for i in ids) / denom] += n

    def percentile(k):
        s = 0
        for value, n in sorted(values.items()):
            s += n
            if s*1000 >= k*8**8:
                return value
        raise ValueError(k)
    return [round(v, 2) for v in [50*sum(success)/sum(totals), percentile(25), percentile(975)]]


for target, focused in [("game", "game"), ("bank", "portfolio"), ("execution", "execution"),
                        ("bank_if_game", "portfolio"), ("execution_if_bank", "execution")]:
    hits = {}
    sizes = {}
    for m in methods:
        hits[m] = [sum(table[i, s, target, m][0] for s in seeds) for i in panels]
        sizes[m] = [sum(table[i, s, target, m][1] for s in seeds) for i in panels]
        assert sizes[m] == sizes["game"]
    n = sizes[focused]
    print(target, "same-board pairs", sum(n))
    print("estimate percent lower upper")
    for m in methods:
        print(m, *bounds(hits[m], n))
    print("difference_pp lower upper")
    for other in ["game", "simple"]:
        if other != focused:
            delta = [a-b for a, b in zip(hits[focused], hits[other], strict=True)]
            print(f"{focused}-{other}", *bounds(delta, n))
    print("panel pairs correct_percent", focused)
    for i in panels:
        print(i, n[i], round(50*hits[focused][i]/n[i], 2))
