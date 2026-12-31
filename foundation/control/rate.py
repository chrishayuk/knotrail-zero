"""Post hoc. Uniform random grant among games with an opportunity at matched counts."""

from authority import g, out, decide, context
from control_metrics import frozen
from statistics import mean
from collections import Counter


def run(rows, ids):
    tables = frozen()["histories"]
    fits = g.load(out / "crossed.gz")["fits"]
    results = []
    for k, h in enumerate(tables):
        suffix = h["tables"]["learn_deployment"][1:]
        strata = []
        for i in ids:
            stats = []
            for _, pairs in rows:
                for s in pairs[i]:
                    if len(s) > 1:
                        granted = s[1 + decide(s[1:], suffix)][1]
                        a = s[0][1]
                        stats.append(
                            (
                                context(s[0]),
                                (granted - a) / 2,
                                a == 1 and granted != 1,
                                a != 1 and granted == 1,
                            )
                        )
            if stats:
                strata.append(stats)
        for f in fits:
            if f["suffix"] != k:
                continue
            record = Counter()
            for group in strata:
                grants = [z for z in group if f["gate"]["decision"][z[0]] == 1]
                for j, key in enumerate(["credit", "lost", "new"], 1):
                    record[key] += sum(z[j] for z in grants)
                    record["random_" + key] += mean(z[j] for z in group) * len(grants)
            results.append((k == f["first"], record))
    return {
        name: {
            key: 100
            * mean(v[key] for flag, v in results if flag == same)
            / (2 * len(rows) * len(ids))
            for key in results[0][1]
        }
        for name, same in [("reuse", True), ("distinct", False)]
    }


if __name__ == "__main__":
    rows = [g.load(out / f"panel{k}.gz") for k in [9, 10]]
    results = {
        name: [run(p, ids) for p in (*rows, rows[0] + rows[1])]
        for name, ids in [("source", range(12)), ("transfer", range(12, 18))]
    }
    g.write(out / "random.json", results)
    for k, v in results.items():
        print(k, v[-1])
