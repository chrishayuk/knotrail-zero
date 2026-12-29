"""Plot only the consequential subset. Bars start at zero."""

from pathlib import Path
import csv

root = Path("results/objectives")
with (root / "diagnostic.csv").open() as f:
    rows = {
        (r["evidence"], r["objective"], r["fit"]): int(r["consequential"])
        for r in csv.DictReader(f)
        if r["vocabulary"] == "direct"
    }
with (root / "mask.csv").open() as f:
    masks = {
        r["evidence"]: int(r["masked_ce"]) - 344
        for r in csv.DictReader(f)
        if r["vocabulary"] == "direct"
    }
with (root / "depth.csv").open() as f:
    depth = list(csv.DictReader(f))
scores = [
    ("Current learner", "ce", "adam"),
    ("Optimised cross-entropy", "ce", "optimum"),
    ("Ignore fully accepted boards", None, None),
    ("Rank accepted above rejected", "order", "optimum"),
]
parts = [
    """<svg xmlns="http://www.w3.org/2000/svg" width="960" height="530" viewBox="0 0 960 530" role="img" aria-labelledby="title desc">
<title id="title">Evidence changes which learning objective works</title>
<desc id="desc">On 274 consequential decisions, ranking reaches 257 with exact evidence and only 149 with Zero's estimates.</desc>
<rect width="960" height="530" rx="16" fill="#112038"/>
<g font-family="Helvetica,Arial,sans-serif">"""
]


def text(x, y, label, size=18, color="#f4f7ff", bold=400, anchor="start"):
    parts.append(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{bold}" text-anchor="{anchor}">{label}</text>'
    )


def rect(x, y, w, h, col):
    parts.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{col}" rx="3"/>'
    )


teal = "#55dfcd"
amber = "#ffc16a"
text(40, 48, "Which objective works depends on the evidence", 31, bold=700)
text(
    40,
    83,
    "Original 480 terms   /   Correct decisions among 274 consequential cases   /   In sample",
    18,
    "#c4d4ea",
)
for label, x, color in [
    ("Zero estimates, 64 simulations per reply", 40, amber),
    ("Exact outcome sets, diagnostic only", 493, teal),
]:
    rect(x, 108, 18, 18, color)
    text(x + 28, 123, label, 18)
for n in [0, 100, 200, 274]:
    x = 339 + n * 2
    rect(x, 163, 1, 290, "#344861")
    text(x, 155, n, 14, "#c4d4ea", anchor="middle")
for j, (title, kind, mode) in enumerate(scores):
    y = 179 + j * 72
    text(313, y + 23, title, 18, anchor="end")
    for i, (source, color) in enumerate([("reply_set", amber), ("exact_set", teal)]):
        n = rows[source, kind, mode] if kind else masks[source]
        rect(340, y + 23 * i, n * 2, 16, color)
        text(348 + n * 2, y + 23 * i + 14, n, 17, color, 700)
text(
    40,
    489,
    "With 4,096 simulations per reply, Zero’s estimates support "
    + depth[-1]["fitted_order"]
    + " correct rankings.",
    19,
    bold=700,
)
text(
    40,
    515,
    "These fits measure capacity on selected cases. Tournament players never see exact labels.",
    16,
    "#c4d4ea",
)
(root / "evidence.svg").write_text("\n".join(parts) + "\n</g></svg>\n")
