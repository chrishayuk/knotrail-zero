"""A single observed partial order with post-freeze outcomes."""

import csv
from investigate import root

with (root / "example.csv").open() as f:
    row = next(r for r in csv.DictReader(f) if r["population"] == "conflicts")
s = row["prefix"]
parts = [
    """<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="496" viewBox="0 0 1020 496" role="img" aria-labelledby="title desc">
<title id="title">One supported preference, two open questions</title>
<desc id="desc">Four searches per move agree that column 1 beats column 5 by more than the margin. Neither comparison with column 7 clears it. The solver later confirms win, loss and draw respectively.</desc>
<rect width="1020" height="496" rx="20" fill="#112137"/>
<g font-family="Helvetica,Arial,sans-serif">"""
]


def text(x, y, label, size=18, color="#eef4ff", weight=400, align="start"):
    parts.append(
        f'<text x="{x}" y="{y}" font-weight="{weight}" font-size="{size}" fill="{color}" text-anchor="{align}">{label}</text>'
    )


def rect(x, y, w, h, fill):
    parts.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}"/>'
    )


text(40, 49, "One supported preference, two open questions", 31, weight=700)
text(
    40,
    84,
    "Red to move   /   Four independent search seeds per action   /   Required separation above 0.10",
    18,
    "#bccfe5",
)
rect(40, 144, 300, 258, "#26466b")
for j in range(7):
    col = [i % 2 for i, c in enumerate(s) if int(c) == j]
    x = 64 + 42 * j
    text(x, 134, j + 1, 17, weight=700, align="middle")
    for h in range(6):
        fill = ["#ffc446", "#f47a65"][col[h]] if h < len(col) else "#112137"
        parts.append(f'<circle cx="{x}" cy="{378 - h * 42}" r="17" fill="{fill}"/>')


def at(v):
    return 504 + (v + 0.21) * 1400


text(380, 136, "Action", 17, "#bccfe5")
text(672, 136, "Zero’s estimates", 17, "#bccfe5", align="middle")
text(925, 136, "Solver", 17, "#bccfe5", align="middle")
for v in [-0.20, -0.15, -0.10, -0.05, 0]:
    rect(at(v), 161, 1, 208, "#415671")
    text(at(v), 395, f"{v:.2f}", 15, "#bccfe5", align="middle")
values = {}
for j, k in enumerate("acb"):
    y = 191 + 73 * j
    color = ["#7ae9d0", "#b9c4ff", "#ffb496"][j]
    vs = [int(row[f"{k}{i}"]) / 10000 for i in range(1, 5)]
    values[k] = vs
    text(380, y + 6, f"Column {1 + int(row[k])}", 18, weight=700)
    rect(at(min(vs)), y - 2, at(max(vs)) - at(min(vs)), 4, color)
    for i, v in enumerate(vs):
        parts.append(
            f'<circle cx="{at(v)}" cy="{y + (i - 1.5) * 7}" r="4.5" fill="{color}"/>'
        )
    text(
        925,
        y + 6,
        ["Loss", "Draw", "Win"][int(row["outcome_" + k])],
        20,
        color,
        700,
        "middle",
    )
assert min(values["a"]) - max(values["b"]) > 0.10
assert all(min(values[a]) - max(values[b]) <= 0.10 for a, b in ["ac", "ca", "bc", "cb"])
text(
    40,
    443,
    "Column 1 outranks column 5. Zero leaves column 7 unresolved against both.",
    22,
    "#7ae9d0",
    700,
)
text(
    40,
    473,
    "Three of the legal moves are shown. The solver assessed them after training.",
    17,
    "#bccfe5",
)
(root / "partial.svg").write_text("\n".join(parts) + "\n</g></svg>\n")
