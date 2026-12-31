"""Disagreement does not imply bias. Measure instability and opportunity separately."""

from analyse import *


def rank(x):
    return {i for i, v in enumerate(x) if v == max(x)}


def study(h, j):
    fit = get(f"teach-{h}-{j}.gz")["inherited"]
    rows = []
    for lines, rep in zip(fit["lines"][512:640], fit["second"], strict=True):
        a = [utility(z[0][1]) for z in lines]
        b = [utility(z[1][1]) for z in lines]
        c = [utility(z[1]) for z in rep]
        top = rank(b)
        other = rank(c)
        x = [u + v for u, v in zip(a, b)]
        y = [u + v for u, v in zip(a, c)]
        if len(rank(x)) == 1:
            runner = sorted(x, reverse=True)
            gap = runner[0] - runner[1]
        else:
            gap = 0
        # Measure lift against a random legal offer under an independent uniform continuation.
        n = len(lines)
        rows.append(
            dict(
                count=n,
                chance=1 / n,
                randomOverlap=len(top & other) / (len(top) * len(other)),
                mixedOverlap=len(rank(x) & rank(y)) / (len(rank(x)) * len(rank(y))),
                gap=gap,
                repeatValue=mean(c[i] for i in top) - mean(c),
                selfValue=max(b) - mean(b),
                agreementWithA=len(rank(a) & top) / (len(rank(a)) * len(top)),
            )
        )
    return {k: mean(r[k] for r in rows) for k in rows[0]}


def run():
    results = []
    for j in range(4):
        by = [study(h, j) for h in range(6)]
        v = {k: ci([r[k] for r in by]) for k in by[0]}
        v["excess"] = ci([r["randomOverlap"] - r["chance"] for r in by])
        results.append(v)
        print(j, {k: round(x[0], 3) for k, x in v.items()})
    put("stability.json", results)


if __name__ == "__main__":
    run()
