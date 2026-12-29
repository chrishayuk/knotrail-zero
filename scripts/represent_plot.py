"""Show how increasing the number of labelled games affects fit and transfer."""

from math import log2
import csv
from represent_data import root
from privileged_data import save
from represent_structure import sizes


def plot():
    with (root / "accuracy.csv").open() as f:
        rates = {
            (r["population"], r["name"]): float(r["conditional_pct"])
            for r in csv.DictReader(f)
            if r["plies"] == "all"
        }
    parts = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="1090" height="465" viewBox="0 0 1090 465" role="img" aria-labelledby="t d">
<title id="t">How does the same table budget transfer?</title>
<desc id="d">Each panel shows the percentage of optimal decisions on training and held-out consequential positions, for increasing numbers of games per history.</desc>
<rect width="1090" height="465" rx="18" fill="#f4f7f6"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#163352">
<text x="34" y="43" font-size="25" font-weight="bold">How does the same table budget transfer?</text>
<text x="34" y="72" font-size="16">Optimal decisions where the outcome can change · 256 tables per player</text>
<path stroke="#19675e" stroke-width="4" d="M754 42h29"/><text font-size="16" x="792" y="48">Training</text>
<path stroke="#93436c" stroke-width="4" d="M879 42h29"/><text font-size="16" x="917" y="48">Held out</text>"""
    ]
    low = min(
        50,
        10
        * int(
            min(
                rates[(pop, arm + "-" + str(n))]
                for arm in ("whole", "recursive")
                for n in sizes[:-1]
                for pop in ("fit", "held")
            )
            // 10
        ),
    )
    for arm, start, title in [
        ("whole", 86, "Board inputs only"),
        ("recursive", 625, "Board and earlier table outputs"),
    ]:

        def y(v):
            return 143 + (100 - v) * 222 / (100 - low)

        parts.append(
            f'<text font-size="18" font-weight="bold" x="{start}" y="114">{title}</text>'
        )
        for p in range(low, 101, 10):
            parts.append(
                f'<path d="M{start} {y(p)}h350" stroke="#ccd7dd"/><text font-size="14" x="{start - 12}" y="{y(p) + 5}" text-anchor="end">{p}%</text>'
            )
        offsets = [start + 70 * log2(n / 32) for n in sizes]
        for a, n in zip(offsets, sizes):
            parts.append(
                f'<text font-size="15" x="{a}" y="395" text-anchor="middle">{n:,}</text>'
            )
        for pop, c in (("fit", "#19675e"), ("held", "#93436c")):
            values = [rates[(pop, arm if n == 1024 else f"{arm}-{n}")] for n in sizes]
            points = " ".join(f"{a},{y(v)}" for a, v in zip(offsets, values))
            parts.append(
                f'<polyline points="{points}" stroke-width="3" fill="none" stroke="{c}"/>'
            )
            for a, v in zip(offsets, values):
                parts.append(f'<circle cx="{a}" cy="{y(v)}" r="4.7" fill="{c}"/>')
            parts.append(
                f'<text font-size="16" font-weight="bold" x="{a + 14}" y="{y(v) + (14 if pop == "held" else -4)}" fill="{c}">{v:.2f}%</text>'
            )
    parts.append(
        '<text x="545" y="438" font-size="16" text-anchor="middle">Solver-labelled games per history · logarithmic scale · three histories pooled</text></g></svg>\n'
    )
    save(root / "transfer.svg", "\n".join(parts))


if __name__ == "__main__":
    plot()
