"""Retrospective cross-panel comparisons. These outcomes never enter training."""

import sys
import random
from statistics import mean

sys.path.insert(0, "search-study/ix")
from choose_outcomes import out as ix, methods, games, dev, test, read, put
from measure import interval
from pathlib import Path

out = Path("search-study/x/results")


def ranks(d, h, n):
    order = random.Random(93030000 + h if n == 0 else 94030000 + h).sample(
        methods, len(methods)
    )
    return sorted(order, key=d.get, reverse=True)


def calculate(h):
    a, b = [read(d / "selection.json")[h] for d in (dev, ix / "repeat-selection")]
    u, v = a["scores"], b["scores"]
    r, s = ranks(u, h, 0), ranks(v, h, 1)
    assert (r[0], s[0]) == (a["pick"], b["pick"])
    g = games(h, test, 32)
    t = games(h, ix / "repeat-test", 32)

    def pool(x, y):
        return {k: (x[k] + y[k]) / 2 for k in x}

    metrics = {}
    for k in (1, 2, 3):
        metrics[f"common{k}"] = len(set(r[:k]) & set(s[:k]))
    metrics["top_in_three"] = mean([r[0] in s[:3], s[0] in r[:3]])
    metrics["rho"] = 1 - 6 * sum((i - s.index(m)) ** 2 for i, m in enumerate(r)) / (
        9 * 80
    )
    metrics["common32top3"] = len(set(ranks(g, h, 0)[:3]) & set(ranks(t, h, 1)[:3]))
    metrics["same32"] = int(ranks(g, h, 0)[0] == ranks(t, h, 1)[0])
    metrics["winner_gap"] = mean([u[r[0]] - u[r[1]], v[s[0]] - v[s[1]]])
    z = pool(g, t)
    metrics["winner_minus_second"] = mean(z[order[0]] - z[order[1]] for order in (r, s))
    metrics["winner16_entry"] = mean(z[order[0]] - z["entry"] for order in (r, s))
    both = ranks(pool(u, v), h, 0)[0]
    metrics["winner32_entry"] = z[both] - z["entry"]
    metrics["extra16"] = metrics["winner32_entry"] - metrics["winner16_entry"]
    metrics["hindsight"] = max(z[m] for m in methods) - z["entry"]
    metrics["cross32_entry"] = mean(
        [g[ranks(t, h, 1)[0]] - g["entry"], t[ranks(g, h, 0)[0]] - t["entry"]]
    )
    return dict(metrics=metrics, first=r, second=s, pooled=both, held=z)


if __name__ == "__main__":
    rows = [calculate(h) for h in range(12)]
    summary = {k: interval([r["metrics"][k] for r in rows]) for k in rows[0]["metrics"]}
    put(out / "opportunity.json", dict(rows=rows, summary=summary))
    print(summary)
