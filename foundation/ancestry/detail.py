"""Secondary diagnostics of actual invocation, paired games and matched first permissions."""

from origins import fetch, out, g, arms, depths
from prospect import chain, games
from authority import decide
from statistics import mean
from permission_scores import stats


def inspect():
    data = fetch("effects")
    fresh = fetch("x0") + fetch("x1")
    test = games(fresh)
    results = {}
    for d in depths:
        histories = data[str(d)]
        summary = {}
        for m in arms:
            actual = []
            forced = []
            late = []
            lost = []
            new = []
            for h, hist in enumerate(histories):
                p = chain(fetch(f"model{h}"), d, m)
                if not hist[m]["admitted"]:
                    p = []
                vals = [decide(s, p) for s in test]
                use = [
                    1 + decide(s[1:], p[1:]) if p and len(s) > 1 else 0 for s in test
                ]
                actual += vals
                forced += use
                late += [s[k][1] - s[min(k, 2)][1] for s, k in zip(test, use)]
                lost.append(
                    sum(s[0][1] == 1 and s[k][1] < 1 for s, k in zip(test, vals))
                )
                new.append(
                    sum(s[0][1] < 1 and s[k][1] == 1 for s, k in zip(test, vals))
                )
            summary[m] = dict(
                ever=[sum(k >= t for k in actual) for t in range(1, d + 1)],
                forced=[sum(k >= t for k in forced) for t in range(1, d + 1)],
                n=len(actual),
                late_net=50 * mean(late),
                late_changed=sum(x != 0 for x in late),
                lost=sum(lost),
                new=sum(new),
            )
        for i, j in [
            ("direct", "ancestral"),
            ("reused", "ancestral"),
            ("cross", "ancestral"),
            ("prospective", "reused"),
        ]:
            vals = [
                [
                    mean(
                        h[i]["openings"][k][ix] - h[j]["openings"][k][ix]
                        for h in histories
                    )
                    for k in range(len(fresh))
                ]
                for ix in (0, 1, 2)
            ]
            summary[i + "-" + j] = dict(
                forced=stats(vals[0]), score=stats(vals[1]), grant=stats(vals[2])
            )
        results[str(d)] = summary
    return results


if __name__ == "__main__":
    result = inspect()
    g.write(out / "depth.json", result)
    print(result["8"]["direct"], result["8"]["ancestral"])
