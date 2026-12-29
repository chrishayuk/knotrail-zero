"""Plot the post-match diagnostic. Every point averages the three histories equally."""

import csv
from math import log2
from statistics import mean
from privileged_data import root, save

with (root / "scale.csv").open() as f:
    rows = list(csv.DictReader(f))
steps = [8, 32, 128, 512, 1024]
out = [
    """<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="480" viewBox="0 0 1000 480" role="img" aria-labelledby="title desc">
<title id="title">How well does perfect instruction transfer?</title>
<desc id="desc">Training accuracy falls from 100% to 75.94%. Accuracy on 3,581 held-out consequential decisions rises from 61.14% to 77.03%. Means over three fixed 576-term vocabularies.</desc>
<rect width="1000" height="480" fill="#f7f9fa" rx="15"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#192947">
<text x="38" y="47" font-size="27" font-weight="bold">How well does perfect instruction transfer?</text>
<text x="38" y="77" font-size="17">Optimal moves where the choice matters · mean of three histories · 576 frozen terms</text>"""
]


def x(n):
    return 90 + 90 * (log2(n) - 3)


def y(p):
    return 112 + 5.75 * (100 - p)


for p in range(60, 101, 10):
    out.append(
        f'<path d="M90 {y(p)}H720" stroke="#d6dfe5"/><text x="74" y="{y(p) + 5}" font-size="15" text-anchor="end">{p}%</text>'
    )
for g in steps:
    out.append(
        f'<text x="{x(g)}" y="401" font-size="16" text-anchor="middle">{g:,}</text>'
    )
out.append(
    '<text x="405" y="445" font-size="17" text-anchor="middle">Training games per history · logarithmic scale</text>'
)
for k, c, label, dy in [
    ("fit", "#8651a2", "Training", 21),
    ("test", "#006e69", "Held out", -20),
]:
    pts = []
    for g in steps:
        vals = [float(r[k + "_pct"]) for r in rows if int(r["games"]) == g]
        assert len(vals) == 3
        m = mean(vals)
        pts.append(f"{x(g)},{y(m)}")
        out.append(f'<circle cx="{x(g)}" cy="{y(m)}" r="5" fill="{c}"/>')
    out.append(
        f'<polyline points="{" ".join(pts)}" fill="none" stroke="{c}" stroke-width="3"/>'
    )
    out.append(
        f'<path d="M728 {y(m)}l18 {dy}h15" fill="none" stroke="{c}"/><text x="773" y="{y(m) + dy + 6}" font-size="18" font-weight="bold" fill="{c}">{label} · {m:.2f}%</text>'
    )
out.append("</g></svg>\n")
save(root / "transfer.svg", "\n".join(out))
