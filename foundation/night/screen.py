"""Read-only reconstruction of initial imitation screening, including failed offers."""

from qualification import check_seal, frozen, lab, load, write
from learners import teach


def trace(g, h):
    panels = teach(g, h, "incremental")
    rows = panels["discovery"]["rows"]

    def margin(row):
        y = row["outcomes"]
        return sum(y[1::2]) - sum(y[::2])

    d = [margin(row) for row in rows]
    candidates = []
    for j in range(15):
        col = [row["features"][j] for row in rows]
        ordered = sorted(col)
        for cut in sorted({ordered[len(col) * q // 32] for q in range(1, 32)}):
            for above in (False, True):
                local = [v for x, v in zip(col, d) if (x > cut) == above]
                yes = sum(v > 0 for v in local)
                tie = local.count(0)
                candidates.append(
                    dict(
                        rule=[j, cut, above],
                        n=len(local),
                        yes=yes,
                        tied=tie,
                        margin=2 * yes - len(local),
                    )
                )
    positive = [c for c in candidates if c["margin"] > 0]
    for method in ("flat", "distilled"):
        fit = load(frozen(g, h, method))
        assert len(fit["steps"]) == len(positive)
        if positive:
            assert len(positive) == 1
            step = fit["steps"][0]
            rule = step["rule"]
            assert step["examined"] == 2 * len(candidates)
            assert [rule["feature"], rule["cut"], rule["above"]] == positive[0]["rule"]
            assert step["discovery_gain"] == 8 * positive[0]["margin"]
            values = [
                margin(row)
                for row in panels["qualification"]["rows"]
                if (row["features"][rule["feature"]] > rule["cut"]) == rule["above"]
            ]
            assert (
                step["qualification"]["net"]
                == 8 * sum(1 if v > 0 else -1 for v in values)
                < 0
            )
    active = [c for c in candidates if c["n"]]
    return dict(
        offers=2 * len(candidates),
        nonempty=len(active),
        positive=positive,
        best=max(active, key=lambda c: c["margin"]),
        ignoring_ties=sum(c["margin"] + c["tied"] > 0 for c in active),
    )


if __name__ == "__main__":
    check_seal()
    results = {g + str(h): trace(g, h) for g in "co" for h in range(6)}
    for g in "co":
        group = [r for k, r in results.items() if k.startswith(g)]
        print(
            g,
            {
                k: sum(r[k] for r in group)
                for k in ("offers", "nonempty", "ignoring_ties")
            },
            [r["positive"] for r in group if r["positive"]],
        )
    write(lab / "screen.json", results)
