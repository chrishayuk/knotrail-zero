"""Verify structural witnesses and draw one pair from the frozen exam."""

from pathlib import Path
import runpy
from collections import Counter

cap = runpy.run_path("scripts/direct-capacity.py")
root = Path("results/zero-iii")
lab = Path("work/zero-iii")
features = cap["features"]
levels = dict(zip("XLDW", range(-1, 3)))
labels = dict(r.split() for r in (root / "referee.txt").read_text().splitlines())
choices = {
    s: (int(z), int(a))
    for s, z, a in (r.split() for r in (root / "choices.txt").read_text().splitlines())
}
cases = [s for s, r in labels.items() if len(set(r) - {"X"}) > 1]
counts = Counter()
for s, v in zip(cases, features(cases), strict=True):
    first = {x: min(c for c in v if v[c] == x) for x in v.values()}
    possible = set(first.values())
    z, a = choices[s]
    assert z in possible
    value = [levels[c] for c in labels[s]]
    best = max(value)
    counts["no optimal move expressible"] += max(value[c] for c in possible) < best
    if value[z] < best and value[a] == best:
        counts["ARENA alone"] += 1
        counts["ARENA alone expressible"] += a in possible
print(counts)
proof = [
    r.split()
    for r in (root / "conflicts.txt").read_text().splitlines()
    if " exact " in r
]
for group in ("301001", "301002", "301003", "match"):
    rows = [r for r in proof if r[0] == group]
    boards = [s for r in rows for s in (r[2], r[5]) if s != "-"]
    assert len(set(map(cap["distinct"], boards))) == len(boards)
    targets = {}
    if group == "match":
        for s in boards:
            v = [levels[c] for c in labels[s]]
            assert v.count(max(v)) == 1
            targets[s] = v.index(max(v))
    else:
        mask = set(boards)
        for r in (lab / f"path-{group}.txt").read_text().splitlines():
            g, s, _, *data = r.split()
            if s in mask:
                n = sum(s.count(str(c)) < 6 for c in range(7))
                targets[s] = int(data[n])
    models = [None] + [
        lab / f"{arm}-{seed}.model"
        for seed in (["301001", "301002", "301003"] if group == "match" else [group])
        for arm in ("local", "wide")
    ]
    for model in models:
        sig = dict(zip(boards, features(boards, model), strict=True))
        still = 0
        for _, _, s, a, b, t, *tail in rows:
            a, b = int(a), int(b)
            assert targets[s] == a
            if t == "-":
                assert b < a
                still += sig[s][a] == sig[s][b]
            else:
                c, d = map(int, tail)
                assert targets[t] == c and (b < a or d < c)
                still += sig[s][a] == sig[t][d] and sig[s][b] == sig[t][c]
        if not model:
            assert still == len(rows)
        print(group, model and model.name, still, "of", len(rows))

left = "6613363363111"
right = left + "66"
v, w = features([left, right])
assert (
    v[2] == w[2] and v[4] == w[4] and (v[2].bit_count(), v[4].bit_count()) == (108, 92)
)
assert (labels[left], labels[right]) == ("LLLLWLL", "LLDLLLX")
parts = [
    """<svg xmlns="http://www.w3.org/2000/svg" width="940" height="545" viewBox="0 0 940 545" role="img" aria-labelledby="ttl desc">
<title id="ttl">Two moves in column 7 reverse the required decision</title>
<desc id="desc">Yellow to play in both positions. The only winning column is 5 on the left. After two moves in column 7, the only drawing column is 3. Every other move loses on either board. The learned features for columns 3 and 5 stay unchanged.</desc>
<rect x="0" width="940" height="545" rx="20" fill="#112139"/><g font-family="system-ui, sans-serif" fill="#eef5ff">
<text x="36" y="45" font-size="25" font-weight="700">Two more stones change the right move</text>
<text x="36" y="78" font-size="16" fill="#c8d7ed">Yellow to play on both boards. White rings mark the two additional stones in column 7.</text>"""
]
for k, s in enumerate([left, right]):
    ox = 92 + 442 * k
    positions = {}
    h = [0] * 7
    for i, c in enumerate(map(int, s)):
        positions[c, h[c]] = i
        h[c] += 1
    best = 4 - 2 * k
    parts.append(
        f'<rect x="{ox - 24}" y="105" width="324" height="278" rx="11" fill="#29558a"/>'
    )
    for c in range(7):
        x = ox + 46 * c
        for j in range(6):
            y = 359 - 46 * j
            i = positions.get((c, j))
            color = "#122743" if i is None else ["#fa716c", "#ffce59"][i % 2]
            stroke = "white" if i is not None and i >= len(left) else "none"
            parts.append(
                f'<circle cx="{x}" cy="{y}" r="18" fill="{color}" stroke="{stroke}" stroke-width="3"/>'
            )
        color = "#70ead5" if c == best else "#adbfd9"
        parts.append(
            f'<text x="{x}" y="408" text-anchor="middle" fill="{color}" font-size="17">{c + 1}</text>'
        )
    label = ["Only column 5 wins", "Only column 3 draws"][k]
    parts.append(
        f'<text x="{ox + 138}" y="446" font-size="20" font-weight="700" fill="#70ead5" text-anchor="middle">{label}</text>'
    )
parts.append("""<path d="M36 466H904" stroke="#425674"/><text x="36" y="496" font-size="16">Column 3 activates the same 108 terms on both boards. Column 5 activates the same 92.</text>
<text x="36" y="521" font-size="16" fill="#c8d7ed">Changing the weights alone cannot reverse their ranking between these positions.</text></g></svg>""")
(root / "conflict.svg").write_text("\n".join(parts) + "\n")
