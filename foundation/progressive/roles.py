"""Exploratory decomposition of local effects and random-response saturation."""

from analyse import *


def sign(x):
    return (x > 0) - (x < 0)


def splits(h, j):
    data = get(f"teach-{h}-{j}.gz")["inherited"]["lines"][512:640]
    no_signal = []
    saturated = []
    legal = []
    for g in data:
        scores = [[sign(a[i][1]) for a in g] for i in [0, 1]]
        saturated.append([int(min(x) == 1) for x in scores])
        no_signal.append([int(min(x) == max(x)) for x in scores])
        legal.append([mean(50 + 50 * y for y in x) for x in scores])
    local = get(f"local-{h}-{j}.gz")
    changed = []
    base = []
    proposal = []
    for r in local:

        def point(k):
            return [50 + 50 * sign(t) for p, t in r["lines"][str(r["candidates"][k])]]

        a = point("rc")
        b = point("512")
        base.append(a)
        proposal.append(b)
        changed.append([p - q for p, q in zip(b, a)])
    return {
        k: list(map(mean, zip(*v)))
        for k, v in dict(
            saturated=saturated,
            no_signal=no_signal,
            legal=legal,
            base=base,
            proposal=proposal,
            change=changed,
        ).items()
    }


if __name__ == "__main__":
    result = []
    for j in range(4):
        data = [splits(h, j) for h in range(6)]
        summary = {a: [ci([r[a][i] for r in data]) for i in range(2)] for a in data[0]}
        print(j, {k: [round(s[0], 3) for s in v] for k, v in summary.items()})
        result.append(summary)
    put("roles.json", result)
