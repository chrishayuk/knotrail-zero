"""Supplementary common-rate comparison including every abstaining stratum."""

from origins import arms, depths, fetch, g, out
from prospect import chain
from authority import decide
from collections import Counter
from math import isclose


def controls():
    panels = fetch("x0") + fetch("x1")
    hist = fetch("effects")
    n = 6 * 24 * len(panels)
    wins = 6 * sum(s[0][1] == 1 for _, p in panels for pair in p for s in pair)
    results = {}
    for d in depths:
        schemes = {"own": arms, "all": arms, "pair": ("direct", "ancestral")}
        totals = {k: {m: Counter() for m in methods} for k, methods in schemes.items()}
        for h in range(6):
            model = fetch(f"model{h}")
            for i in range(12):
                seq = [s for _, p in panels for s in p[i] if len(s) > 1]
                if not seq:
                    continue
                counts = {}
                for m in arms:
                    path = chain(model, d, m)
                    active = hist[str(d)][h][m]["admitted"]
                    c = Counter()
                    for s in seq:
                        j = decide(s, path) if active else 0
                        f = 1 + decide(s[1:], path[1:])
                        assert j in (0, f)
                        c["k"] += int(j > 0)
                        for key, index in [("", j), ("random_", f)]:
                            a, b = s[0][1], s[index][1]
                            c[key + "credit"] += (b - a) / 2
                            c[key + "loss"] += int(a == 1 and b < 1)
                            c[key + "new"] += int(a < 1 and b == 1)
                    counts[m] = c
                for key, methods in schemes.items():
                    for m in methods:
                        c = counts[m]
                        k = (
                            c["k"]
                            if key == "own"
                            else min(counts[a]["k"] for a in methods)
                        )
                        if not k:
                            continue
                        for q, x in c.items():
                            totals[key][m][q] += (
                                x
                                * k
                                / (len(seq) if q.startswith("random_") else c["k"])
                            )
        for key, methods in totals.items():
            for m, c in methods.items():
                methods[m] = {"rate": 100 * c["k"] / n}
                for prefix in ("", "random_"):
                    methods[m].update(
                        {
                            prefix + "score": 50 + 100 * c[prefix + "credit"] / n,
                            prefix + "retention": 100 - 100 * c[prefix + "loss"] / wins,
                            prefix + "new_per_100": 100 * c[prefix + "new"] / n,
                        }
                    )
            if key != "own":
                assert len({v["rate"] for v in methods.values()}) == 1
        for m, r in totals["own"].items():
            row = g.load(out / "summary.json")[str(d)][m]
            assert isclose(r["retention"], 100 - row["lost"])
            assert isclose(r["random_score"], 50 + row["rate"]["random"])
        results[str(d)] = totals
    return results


if __name__ == "__main__":
    g.write(out / "matched.json", controls())
