"""Summarise the audited timing rows. N counts tree simulations, including terminal hits."""

from pathlib import Path
from collections import defaultdict
from statistics import median, mean, stdev
from math import sqrt
import csv

root = Path("results/crossover")
limits = {1: 64, 5: 64, 10: 128, 25: 64, 100: 64, 1000: 16}
records = defaultdict(dict)
for path in sorted([*root.glob("clock-*.txt"), *root.glob("extended-*.txt")]):
    for r in path.read_text().splitlines():
        ms, key, line, z, *raw = r.split()
        key = int(key)
        ms = int(ms)
        assert key not in records[ms]
        calls = [[], []]
        for turn, x in enumerate(raw):
            n, cost = x.split("/")
            calls[(key + turn) % 2].append((int(n), float(cost)))
        records[ms][key] = (2 - int(z), calls)


def margin(xs):
    return 1.96 * stdev(xs) / sqrt(len(xs))


def scores(d, n):
    return [(d[i][0] + d[i + 1][0]) * 25 for i in range(0, 2 * n, 2)]


def render():
    rows = []
    for ms, count in limits.items():
        d = records[ms]
        assert sorted(d) == list(range(2 * count))
        xs = scores(d, count)
        common = scores(d, 16)
        points = [p for p, _ in d.values()]
        row = [
            ms,
            len(d),
            points.count(2),
            points.count(1),
            points.count(0),
            mean(xs),
            round(margin(xs), 2),
            mean(common),
        ]
        for j in (1, 0):
            calls = [c for _, traces in d.values() for c in traces[j]]
            ns, t = zip(*calls)
            row.extend(
                [
                    len(ns),
                    round(mean(t), 2),
                    median(ns),
                    round(mean(ns), 2),
                    round(100 * ns.count(1) / len(ns), 2),
                ]
            )
        rows.append(row)
    return rows


if __name__ == "__main__":
    rows = render()
    with (root / "clock.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "ms games wins draws losses guided_pct margin_pp first_16_pairs_pct".split()
            + [
                f"{p}_{k}"
                for p in ["guided", "arena"]
                for k in [
                    "moves",
                    "mean_cpu_us",
                    "median_sims",
                    "mean_sims",
                    "one_sim_pct",
                ]
            ]
        )
        writer.writerows(rows)
    for row in rows:
        print(*row)
    # Show the descriptive variation over paired openings, including the small
    # upper rung, rather than interpolating a threshold between tested clocks.
    import math

    def x(ms):
        return 84 + math.log10(ms) * 265

    ymax = max(70, 5 * math.ceil(max(r[5] + r[6] for r in rows) / 5) + 5)
    ymin = min(30, 5 * math.floor(min(r[5] - r[6] for r in rows) / 5) - 5)

    def y(pct):
        return 375 - 292 * (pct - ymin) / (ymax - ymin)

    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 486" role="img" aria-labelledby="title desc">
<title id="title">Zero Guided score against ARENA under six processor clocks</title>
<desc id="desc">The horizontal axis uses a logarithmic scale. Bars indicate approximate 95 percent intervals over opening pairs. All points use both colours.</desc>
<rect width="960" height="486" rx="18" fill="#111c2c"/>
<g font-family="system-ui, sans-serif" fill="#e3eaf4">
<text x="38" y="37" font-size="22" font-weight="600">Zero Guided versus ARENA</text>
<text x="38" y="61" font-size="14" fill="#acbbce">Score, both colours · Bars show approximate 95% intervals across opening pairs</text>"""
    ]
    for pct in range(ymin, ymax + 1, 5):
        dash = 'stroke-dasharray="6 4"' if pct == 50 else ""
        color = "#c7d8f0" if pct == 50 else "#27394f"
        svg.append(
            f'<path d="M70 {y(pct)} H920" stroke="{color}" {dash}/><text x="58" y="{y(pct) + 5}" text-anchor="end" fill="#b7c6d8" font-size="14">{pct}%</text>'
        )
    points = " ".join(f"{x(r[0])},{y(r[5])}" for r in rows)
    svg.append(
        f'<polyline points="{points}" fill="none" stroke="#58dddb" stroke-width="2.5"/>'
    )
    for ms, n, _, _, _, pct, err, *_ in rows:
        xx = x(ms)
        top = y(pct + err)
        bot = y(pct - err)
        svg.append(f'''<path d="M{xx} {top}V{bot}M{xx - 7} {top}h14M{xx - 7} {bot}h14" stroke="#72caca" stroke-width="1.6"/>
<circle cx="{xx}" cy="{y(pct)}" r="6" fill="#58dddb" stroke="#111c2c" stroke-width="2"/>
<g text-anchor="middle"><text x="{xx}" y="{top - 10}" fill="#86f3eb" font-weight="600" font-size="15">{pct:.2f}%</text>
<text x="{xx}" y="401" font-size="16">{ms:,} ms</text><text x="{xx}" y="422" fill="#b7c6d8" font-size="13">{n} games</text></g>''')
    svg.append(
        '<text x="38" y="462" font-size="14" fill="#b7c6d8">CPU per move, log scale · At 1 ms the neural model averaged 1.20 ms despite time carry.</text></g></svg>'
    )
    (root / "ladder.svg").write_text("\n".join(svg) + "\n")
