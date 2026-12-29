"""Build an offline interval chart directly from the independently audited summaries."""

import csv
from pathlib import Path
import sys

base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/clock-cup")
with (base / "scores.csv").open() as f:
    rows = list(csv.DictReader(f))
assert [r["budget"] for r in rows] == ["direct", "25", "100", "250", "500", "1000"]
parts = [
    """<svg viewBox="0 0 960 486" width="960" height="486" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc">
<title id="title">Zero's paired match scores against ARENA Education</title>
<desc id="desc">Horizontal intervals show approximate 95 percent confidence limits. One second was the primary comparison. Draws score half a point.</desc>
<rect width="960" height="486" rx="18" fill="#102035"/>
<g fill="#e3eefa" font-family="system-ui, sans-serif">
<text x="34" y="43" font-size="24" font-weight="700">Knotrail Zero vs ARENA Education</text>
<text x="34" y="72" fill="#c0d2e4" font-size="16">Both colours per opening   ·   5,632 games   ·   95% intervals over opening pairs</text>
<g fill="#a6bdd1" font-size="13" font-weight="600">
<text x="34" y="110">MATCH</text><text x="180" y="110" text-anchor="end">GAMES</text>
<text x="705" y="110">ZERO SCORE</text><text x="812" y="110">INTERVAL</text></g>"""
]
# Keep the scale independent of which side won.
lo, hi = 10, 70


def x(p):
    return 212 + 460 * (float(p) - lo) / (hi - lo)


for p in range(lo, hi + 1, 10):
    colour = "#f3c47a" if p == 50 else "#31465a"
    parts.append(
        f'<path d="M{x(p)} 128V411" stroke="{colour}" stroke-width="{2 if p == 50 else 1}"/><text x="{x(p)}" y="110" font-size="13" text-anchor="middle" fill="{colour if p == 50 else "#a6bdd1"}">{p}%</text>'
    )
for j, r in enumerate(rows):
    a, b, m = [float(r[k]) for k in ["low", "high", "pct"]]
    assert lo <= a <= m <= b <= hi
    y = 147 + 48 * j
    c = "#95bffa" if j == 0 else "#64dfc7"
    label = "Direct" if j == 0 else "1 s  ★" if j == 5 else r["budget"] + " ms"
    parts.append(f'''<g font-size="16">
<text x="34" y="{y + 5}">{label}</text>
<text x="180" y="{y + 5}" text-anchor="end">{int(r["games"]):,}</text>
<path d="M{x(a)} {y}H{x(b)}M{x(a)} {y - 7}v14M{x(b)} {y - 7}v14" fill="none" stroke="{c}" stroke-width="2.5"/>
<circle cx="{x(m)}" cy="{y}" r="6" stroke="#102035" stroke-width="1.5" fill="{c}"/>
<text x="705" y="{y + 5}" font-weight="700" fill="{c}">{m:.2f}%</text>
<text x="812" y="{y + 5}" fill="#cadbea" font-size="15">{a:.2f}–{b:.2f}%</text></g>''')
parts.append("""<path d="M34 423H924" stroke="#3a5269"/>
<text x="34" y="454" font-size="15" fill="#c0d2e4">Direct uses no search. Guided uses equal process CPU allowances per move.   ★ Primary test</text></g></svg>""")
(base / "ladder.svg").write_text("\n".join(parts) + "\n")
