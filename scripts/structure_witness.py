"""Produce a checkable example of interference between different compatible pairs."""

from structure_diagnose import lines
from structure_pairs import root, cap


def render():
    labels = dict(r.split() for r in lines("conflict-labels.txt"))
    boards = ["642013444222", "264310444222"]
    pairs = [row.split()[1:3] for row in lines("theory.txt") if row.split()[3] == "1"]
    assert all(any(s in p for p in pairs) for s in boards)
    assert not any(set(p) == set(boards) for p in pairs)
    assert [labels[s] for s in boards] == ["LLDLLLL", "LLDDWLL"]
    a, b = cap["features"](boards)
    assert a[2] == b[2] and a[4] == b[4] and a[2] != a[4]
    parts = [
        """<svg xmlns="http://www.w3.org/2000/svg" width="940" height="620" viewBox="0 0 940 620" role="img" aria-labelledby="title desc">
<title id="title">Two boards require opposite rankings</title>
<desc id="desc">Column 3 alone saves a draw on the left. Column 5 alone wins on the right. Both columns activate the same respective features across boards.</desc>
<rect width="940" height="620" rx="20" fill="#101c30"/>
<g font-family="Helvetica, Arial, sans-serif" text-anchor="middle" fill="#f7f8fa">"""
    ]

    def text(x, y, msg, size, color="#f7f8fa", weight=400):
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{msg}</text>'
        )

    text(470, 45, "One policy, two incompatible decisions", 30, weight=700)
    text(
        470,
        78,
        "Gold to move on both boards. Rings mark the two stones that change colour.",
        18,
        "#c4d5e8",
    )
    for i, s in enumerate(boards):
        x = 242 + i * 456
        text(
            x,
            120,
            ["Only column 3 saves a draw", "Only column 5 wins"][i],
            22,
            weight=700,
        )
        parts.append(
            f'<rect x="{x - 176}" y="160" width="352" height="304" fill="#25446d" rx="14"/>'
        )
        for j, col in enumerate(cap["distinct"](s)):
            left = x + 48 * (j - 3)
            color = "#74edc2" if j == [2, 4][i] else "#c4d5e8"
            text(left, 149, j + 1, 17, color, 700)
            for h in range(6):
                y = 432 - 48 * h
                fill = (
                    ["#ffc845", "#ef7666"][int(col[h])] if h < len(col) else "#101c30"
                )
                stroke = "white" if (j, h) in ((4, 0), (6, 0)) else "none"
                parts.append(
                    f'<circle cx="{left}" cy="{y}" r="19" fill="{fill}" stroke="{stroke}" stroke-width="3"/>'
                )
            text(
                left,
                490,
                {"W": "Win", "D": "Draw", "L": "Loss"}[labels[s][j]],
                16,
                color,
            )
        text(
            x, 528, ["Score 3 ≥ score 5", "Score 5 &gt; score 3"][i], 22, "#74edc2", 700
        )
    text(
        470,
        570,
        "Each of columns 3 and 5 activates exactly the same terms on both boards.",
        18,
    )
    text(
        470,
        596,
        "Every reweighting preserves that ordering. A tie goes to the leftmost column.",
        18,
        "#c4d5e8",
    )
    (root / "witness.svg").write_text("\n".join(parts) + "\n</g></svg>\n")


if __name__ == "__main__":
    render()
