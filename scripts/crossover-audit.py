"""Recompute score tables and paired comparisons from moves, without a model."""

from pathlib import Path
from collections import Counter
import math
import json
import hashlib
from statistics import mean, stdev, median
import sys

if not __debug__:
    raise ValueError("run without -O")
root = Path("results/crossover")


def rows(p):
    return [r.split() for r in p.read_text().splitlines()]


def phase(d):
    return 0 if d < 14 else 1 if d < 28 else 2


def comparison(tag, a, b):
    delta = [int(x) - int(y) for x, y in zip(a, b, strict=True)]
    n = len(a)
    plus, minus = delta.count(1), delta.count(-1)
    m = plus + minus
    p = min(1, 2 * sum(math.comb(m, i) for i in range(min(plus, minus) + 1)) / (2**m))
    print(
        tag,
        n,
        "right",
        sum(a),
        sum(b),
        "discordant",
        plus,
        minus,
        "diff pp",
        round(100 * mean(delta), 3),
        "margin",
        round(196 * stdev(delta) / math.sqrt(n), 3),
        "McNemar",
        round(p, 6),
    )


def classify(tag, decisions):
    # Rows are (ply, column outcomes, chosen column) for choices with >=2 outcomes.
    for ph in [None, 0, 1, 2]:
        selected = [
            (max(s), s[int(m)]) for d, s, m in decisions if ph is None or ph == phase(d)
        ]
        c = Counter(selected)
        w, d, lost = c[1, 0], c[1, -1], c[0, -1]
        print(
            tag,
            ph,
            len(selected),
            "win roots",
            sum(x == 1 for x, y in selected),
            "WD WL DL",
            w,
            d,
            lost,
            "units",
            w + 2 * d + lost,
            "accuracy",
            round(100 * (1 - (w + d + lost) / len(selected)), 2),
        )


data = Path("work/crossover/pons.json")
assert (
    hashlib.sha256(data.read_bytes()).hexdigest()
    == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
)
cases = json.loads(data.read_text())["positions"]
assert len(cases) == 6705
labels = []
for case in cases:
    scores = [-2 if x == -1000 else (x > 0) - (x < 0) for x in case["scores"]]
    assert len(set(scores) - {-2}) >= 2
    labels.append(scores)
correct = {}
for p in sorted(root.glob("*-pons.txt")):
    for name, sims, count, moves in rows(p):
        assert len(moves) == 6705 and name not in correct
        decisions = [
            (r["depth"], s, m) for r, s, m in zip(cases, labels, moves, strict=True)
        ]
        assert all(s[int(m)] != -2 for _, s, m in decisions)
        correct[name] = [s[int(m)] == max(s) for _, s, m in decisions]
        assert sum(correct[name]) == int(count)
        if name in ["ARENA", "guided", "direct", "champion", "pilot"]:
            classify(name, decisions)
        else:
            print(name, count, round(100 * int(count) / 6705, 2))
assert len(correct) == 24
assert sum(correct["ARENA"]) == 6026
assert sum(correct["guided"]) == 6081
comparison("Pons", correct["guided"], correct["ARENA"])
comparison("direct", correct["direct"], correct["ARENA"])


def validate(game):
    b = [[] for _ in range(7)]
    for i, c in enumerate(map(int, game)):
        assert c in range(7) and len(b[c]) < 6
        who = i % 2
        y = len(b[c])
        b[c].append(who)

        def has(a, r):
            return 0 <= a < 7 and 0 <= r < len(b[a]) and b[a][r] == who

        if i >= 6 and any(
            all(has(c + j * dx, y + j * dy) for j in range(k, k + 4))
            for dx, dy in [(0, 1), (1, 1), (1, 0), (1, -1)]
            for k in range(-3, 1)
        ):
            assert i == len(game) - 1
            return who
    assert len(game) == 42
    return None


if "--exam" in sys.argv:
    sys.exit()
openings = None
total = 0
for p in [
    root / "reference-games.txt",
    root / "handoff.txt",
    *sorted(root.glob("fit-*.txt")),
    *sorted(root.glob("*-[0-9]*-games.txt")),
    *sorted(root.glob("even-*.txt")),
]:
    entries = rows(p)
    if p.name.startswith("even-"):
        assert len(entries) == (1 if p.stem.endswith("-10000") else 2)
    elif p.name == "reference-games.txt":
        assert len(entries) == 5
    elif p.name == "handoff.txt" or p.name.startswith("fit-"):
        assert len(entries) == 6
    else:
        assert len(entries) == (6 if p.name.startswith("K-") else 12)
    for a, n, b, k, w, d, lost, bits, *lines in entries:
        assert len(lines) == len(bits) and len(lines) in {64, 192, 256}
        assert [bits.count(x) for x in "210"] == list(map(int, (w, d, lost)))
        if openings is None:
            openings = [s[:6] for s in lines[::2]]
            assert len(set(openings)) == 128
        for i, line in enumerate(lines):
            assert line[:6] == openings[i // 2]
            winner = validate(line)
            assert int(bits[i]) == (1 if winner is None else 2 * int(winner == i % 2))
        total += len(lines)
        pairs = [25 * (int(x) + int(y)) for x, y in zip(bits[::2], bits[1::2])]
        print(
            p.stem,
            a,
            b,
            w,
            d,
            lost,
            round(mean(pairs), 2),
            round(1.96 * stdev(pairs) / math.sqrt(len(pairs)), 2),
        )
        if a == "ARENA" and b == "guided" and n == "0" and k == "100":
            panel = lines
            results = bits
assert total == 23 * 256 + 6 * 256 + 60 * 192 + 2 * 64 + 4 * 256
print("Verified", total, "games")
states = {}
for s, label, g, d, a in rows(root / "played.txt")[1:]:
    values = [{"X": -2, "L": -1, "D": 0, "W": 1}[c] for c in label]
    assert len(values) == 7 and all(
        (s.count(str(i)) == 6) == (v == -2) for i, v in enumerate(values)
    )
    assert s not in states and all(values[int(c)] != -2 for c in (a, g, d))
    states[s] = (values, (a, g, d))
assert set(states) == {line[:i] for line in panel for i in range(6, len(line))}
for j, name in enumerate(["Arena-shared", "Guided-shared", "Direct-shared"]):
    classify(
        name,
        [(len(s), v, m[j]) for s, (v, m) in states.items() if len(set(v) - {-2}) > 1],
    )
turns = [[], []]
ledger = Counter()
first = Counter()
mistakes = Counter()
last = Counter()
for i, line in enumerate(panel):
    outcome = int(results[i]) - 1
    initial = max(states[line[:6]][0]) * (-1) ** (i % 2)
    ledger[initial, outcome] += 1
    won = set()
    drops = []
    for t in range(6, len(line)):
        who = (t + i) % 2
        v, choices = states[line[:t]]
        assert line[t] == choices[who], (i, t, line, choices)
        before = max(v)
        after = v[int(line[t])]
        expected = (
            -max(states[line[: t + 1]][0])
            if t + 1 < len(line)
            else outcome * (-1) ** who
        )
        assert after == expected, (i, t, line, v, after, expected)
        if before == 1 and who not in won:
            first[who, outcome * (-1) ** who] += 1
            won.add(who)
        if len(set(v) - {-2}) > 1:
            turns[who].append((t, v, line[t]))
        if after < before:
            mistakes[who, t, before, after] += 1
            drops.append((who, t, before, after))
    if initial != outcome and drops:
        who, t, before, after = drops[-1]
        last[who, phase(t), before, after] += 1
print("initial ARENA vs final", sorted(ledger.items()))
print("first own winning turn by player and result", sorted(first.items()))
print("last drop changed result from opening", sorted(last.items()))
for who, name in enumerate(["ARENA-live", "Guided-live"]):
    classify(name, turns[who])
    print(
        name,
        "common drops",
        [(k, v) for k, v in mistakes.most_common() if k[0] == who][:6],
    )

limits = {1: 64, 5: 64, 10: 128, 25: 64, 100: 64, 1000: 16}
clock = {ms: {} for ms in limits}
for p in sorted([*root.glob("clock-*.txt"), *root.glob("extended-*.txt")]):
    for ms, i, line, z, *moves in rows(p):
        i = int(i)
        ms = int(ms)
        assert line[:6] == openings[i // 2] and i not in clock[ms]
        winner = validate(line)
        assert int(z) == (1 if winner is None else 2 * int(winner == i % 2))
        assert len(moves) == len(line) - 6
        calls = [[], []]
        for j, item in enumerate(moves):
            n, us = map(float, item.split("/"))
            assert us > 0 and n >= 1 and n.is_integer()
            calls[(j + i) % 2].append((int(n), us))
        clock[ms][i] = (100 - int(z) * 50, calls)
for ms, games in clock.items():
    if "--partial" not in sys.argv:
        assert sorted(games) == list(range(limits[ms] * 2))
    pairs = [
        (games[i][0] + games[i + 1][0]) / 2
        for i in range(0, 2 * limits[ms], 2)
        if i in games and i + 1 in games
    ]
    if len(pairs) < 2:
        continue
    print(
        "Clock",
        ms,
        len(pairs),
        mean(pairs),
        round(1.96 * stdev(pairs) / math.sqrt(len(pairs)), 2),
    )
    for who in [1, 0]:
        calls = [c for _, traces in games.values() for c in traces[who]]
        counts, times = zip(*calls)
        print(
            "guided" if who else "ARENA",
            len(times),
            round(mean(times), 2),
            median(counts),
            round(mean(counts), 2),
            max(counts),
        )
print("Clock games", sum(map(len, clock.values())))


# Check teacher source overlap after the fit, accounting for transpositions and mirrors.
def encoding(s, reflected):
    h = [0] * 7
    boards = [0, 0]
    for j, c in enumerate(map(int, s)):
        col = 6 - c if reflected else c
        boards[(len(s) + j) % 2] |= 1 << (8 * h[col] + col)
        h[col] += 1
    return tuple(boards)


pool = set()
for p in sorted(root.glob("source-*.txt")):
    pool.update((int(x), int(y)) for x, y, *_ in rows(p))
excluded = {
    i
    for i, r in enumerate(cases)
    if any(encoding(r["moves"], mirror) in pool for mirror in (True, False))
}
print("Post-fit examination overlap", len(excluded))
for key in ["direct", "guided"]:
    print(key, "clean", sum(x for i, x in enumerate(correct[key]) if i not in excluded))
early = [v for src, _, v, *_ in rows(root / "opening.txt") if src == "new"]
metrics = {}
for seed in range(247001, 247004):
    matches = rows(root / f"fit-{seed}.txt")
    scores = rows(root / f"exam-{seed}.txt")
    small = rows(root / f"early-{seed}.txt")
    assert len(matches) == len(scores) == len(small) == 6
    for game, exam, control in zip(matches, scores, small, strict=True):
        name, n, right, seq = exam
        assert game[2:4] == control[:2] == [name, n]
        assert len(seq) == len(labels)
        hits = [row[int(c)] == max(row) for row, c in zip(labels, seq, strict=True)]
        assert int(right) == sum(hits)
        panel_score = sum(hit for j, hit in enumerate(hits) if j not in excluded)
        moves = control[-1]
        small_score = sum(
            v[int(m)] == ("W" if "W" in v else "D")
            for m, v in zip(moves, early, strict=True)
            if len(set(v) - {"X"}) > 1
        )
        points = 100 - 50 * mean(map(int, game[7]))
        metrics.setdefault((name.split("-")[0], n), []).append(
            (int(right), panel_score, small_score, points)
        )
for key, group in metrics.items():
    assert len(group) == 3
    print(
        key,
        "Pons, filtered, early, player score",
        group,
        "mean",
        [round(mean(col), 3) for col in zip(*group)],
    )
