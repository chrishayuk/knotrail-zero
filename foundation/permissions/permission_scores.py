"""Paired complete-game credit and retrospective bounds. Each policy is [prefix ID, permission]."""

from statistics import mean, stdev
from math import sqrt
from generate import load, out, write

pin = load(out / "pin.json")
refs = pin["refs"]
final = [r[-1] for r in refs]
ids = range(max(final) + 1)
# At most 25 placements in 16..40 empties even with forced passes.
caps = [*range(25), "repeat"]


def stop(rule, t, features):
    if rule == "repeat":
        return False
    if isinstance(rule, int):
        return t >= rule
    j, cut, above = rule
    return t > 0 and (([t, *features][j] > cut) == above)


def at(s, rule):
    for t, z in enumerate(s[:-1]):
        if stop(rule, t, z[3:7]):
            return t
    return len(s) - 1


def games(rows, policy, vs=1):
    i, r = policy
    return [s[at(s, r)][1] for row in rows for s in row[vs][i]]


def stats(v):
    m = mean(v)
    e = 1.96 * stdev(v) / sqrt(len(v))
    return [round(x * 100, 6) for x in (m, m - e, m + e)]


def paired(z):
    return [(a + b + 2) / 4 for a, b in zip(z[::2], z[1::2])]


def summary(rows, policies):
    zs = [games(rows, p) for p in policies]
    base = games(rows, [0, 0])
    scores = [paired(z) for z in zs]
    return dict(
        score=stats(list(map(mean, zip(*scores)))),
        fit=[mean(s) * 100 for s in scores],
        better=sum(a > b for z in zs for a, b in zip(z, base)),
        worse=sum(a < b for z in zs for a, b in zip(z, base)),
        exposures=len(base) * len(zs),
    )


def frontier(rows):
    scores = [[mean(paired(games(rows, [i, c]))) * 100 for c in caps] for i in ids]
    common = max(range(len(caps)), key=lambda j: sum(scores[i][j] for i in final))

    def best(group):
        i, j = max(
            ((i, j) for j in range(len(caps)) for i in group),
            key=lambda t: scores[t[0]][t[1]],
        )
        return [i, caps[j]]

    plans = dict(
        common=[[i, caps[common]] for i in final],
        by_fit=[best([i]) for i in final],
        by_revision=[best(r) for r in refs],
        single=[best(ids)],
    )
    return dict(
        scores=scores,
        plans=plans,
        maximum={k: summary(rows, v)["score"][0] for k, v in plans.items()},
        hindsight_game=100
        * mean(
            (max(z[1] for i in r for z in row[1][i][seat]) + 1) / 2
            for r in refs
            for row in rows
            for seat in [0, 1]
        ),
        max_uses=max(len(s) - 1 for row in rows for pair in row[1] for s in pair),
    )


if __name__ == "__main__":
    f = frontier(load(out / "panel0.gz"))
    write(out / "frontier.json", f)
    print({k: v for k, v in f.items() if k != "scores"})
