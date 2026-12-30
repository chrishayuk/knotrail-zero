"""Draw the retention result from root identities, independent of trajectory.csv."""

from measure import load, interval, out
from pathlib import Path
import sys


def observations():
    rows = [[] for _ in range(11)]
    for h in range(36):
        d = load(f"confirm/proof-{h}.gz")
        for i in range(11):
            j = d["names"].index(f"P.{i}")
            wins = {r for r, (_, v) in enumerate(d["rows"]) if v[2 * j + 1] == 1}
            if not i:
                start = wins
            rows[i].append(
                (len(wins - start), len(start - wins), len(wins) - len(start))
            )
    return [[interval([r[j] for r in group]) for group in rows] for j in range(3)]


def render():
    lines = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 460" width="980" height="460" role="img" aria-labelledby="title desc">
<title id="title">New wins and forgotten wins across ten offline updates</title>
<desc id="desc">On 1,024 shared six-empty Othello positions, the mean of 36 learners ends with 47.28 new guaranteed wins and 31.11 missing old wins. Net improvement is 16.17. Most changes occur in the first update.</desc>
<rect width="980" height="460" rx="15" fill="#f8faf9"/>
<g font-family="system-ui, sans-serif" fill="#152d32">
<text x="42" y="44" font-size="25" font-weight="650">Most gains and losses arrive together</text>
<text x="42" y="75" font-size="16">Mean guaranteed wins relative to entry · 36 priority learners · 1,024 shared endgames</text>"""
    ]

    def x(i):
        return 70 + i * 66

    def y(v):
        return 360 - 4.55 * v

    for val in range(0, 51, 10):
        lines.append(
            f'<path d="M70 {y(val)}H730" stroke="#cedbd9"/><text x="53" y="{y(val) + 5}" font-size="14" text-anchor="end">{val}</text>'
        )
    for i in range(11):
        lines.append(
            f'<text x="{x(i)}" y="384" font-size="14" text-anchor="middle">{i}</text>'
        )
    for (color, tag), series in zip(
        [
            ("#006e61", "New wins held"),
            ("#ae4d23", "Originals missing"),
            ("#4154a4", "Net gain"),
        ],
        observations(),
        strict=True,
    ):
        region = [(x(i), y(t[2])) for i, t in enumerate(series)] + [
            (x(i), y(t[1])) for i, t in reversed(list(enumerate(series)))
        ]
        points = " ".join(f"{a},{b:.2f}" for a, b in region)
        lines.append(f'<polygon points="{points}" fill="{color}" fill-opacity=".14"/>')
        curve = " ".join(f"{x(i)},{y(t[0]):.2f}" for i, t in enumerate(series))
        lines.append(
            f'<polyline points="{curve}" stroke="{color}" stroke-width="3" fill="none"/>'
        )
        for i, t in enumerate(series):
            lines.append(
                f'<circle cx="{x(i)}" cy="{y(t[0]):.2f}" r="4" fill="{color}"><title>Cycle {i} · {tag} {t[0]:.2f} [{t[1]:.2f}, {t[2]:.2f}]</title></circle>'
            )
        val = series[-1][0]
        lines.append(
            f'<text x="755" y="{y(val) - 3:.2f}" font-size="22" font-weight="700" fill="{color}">{val:.2f}</text><text x="755" y="{y(val) + 19:.2f}" font-size="16">{tag}</text>'
        )
    lines.append("""<text x="400" y="411" text-anchor="middle" font-size="15">Offline cycle</text>
<text x="42" y="440" font-size="14" fill="#41595e">Shading shows pointwise 95% intervals across training histories. A recovered original win counts as retained.</text>
</g></svg>""")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p: Path = out.parent / "retention.svg"
    s = render()
    if "build" in sys.argv:
        p.write_text(s)
    assert p.read_text() == s
