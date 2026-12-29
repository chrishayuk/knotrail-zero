"""Audit phase, ablation and role-switch results. All statistics use frozen rows."""

from collections import Counter
from pathlib import Path
from statistics import mean, stdev
from math import sqrt

root = Path("results/crossover")


def read(p):
    return [row.split() for row in (root / p).read_text().splitlines()]


new = []
bank = {}
for source, s, v, d, a, m in read("opening.txt")[1:]:
    if source == "new":
        new.append((s, v, d, a, m))
    valid = set(v) - {"X"}
    assert len(v) == 7 and len(m) == 6 and all(v[int(c)] != "X" for c in d + a + m)
    if len(valid) < 2:
        continue
    target = "W" if "W" in v else "D"
    y = [v[int(c)] == target for c in d + a + m]
    phase = 0 if len(s) < 14 else 1 if len(s) < 28 else 2
    keys = (
        [f"match{phase}", "match"]
        if source == "match"
        else ["move" + str(len(s.replace("-", "")) + 1), "new"]
    )
    for key in keys:
        bank.setdefault(key, []).append(y)
assert len(new) == 697
for key, all_y in bank.items():
    cols = list(zip(*all_y))
    print(
        key, len(all_y), [sum(a) for a in cols], [round(100 * mean(a), 2) for a in cols]
    )
    for j in (5, 6, 7):
        print(
            j,
            "fixed",
            sum(a and not b for a, b in zip(cols[j], cols[3])),
            "broke",
            sum(b and not a for a, b in zip(cols[j], cols[3])),
        )
for seed, kind, n, moves in read("range.txt"):
    acc = []
    for (_, v, *_), c in zip(new, moves, strict=True):
        valid = set(v) - {"X"}
        if len(valid) > 1:
            acc.append(v[int(c)] == ("W" if "W" in v else "D"))
    print(seed, kind, n, sum(acc), round(100 * mean(acc), 2))
matches = read("handoff.txt")
assert matches[0][7:] == read("reference-games.txt")[2][7:]


def score(bits):
    return [25 * (int(a) + int(b)) for a, b in zip(bits[::2], bits[1::2])]


baseline = score(matches[0][7])
for a, _, b, _, w, d, lost, bits, *lines in matches:
    delta = [y - x for x, y in zip(baseline, score(bits), strict=True)]
    print(
        a,
        b,
        "ARENA seat",
        mean(score(bits)),
        "change",
        mean(delta),
        "margin",
        round(1.96 * stdev(delta) / sqrt(128), 2),
    )
records = {s: (label, [a, g]) for s, label, g, d, a in read("played.txt")[1:]}
wins = Counter()
fall = Counter()
for i, line in enumerate(matches[0][8:]):
    game = []
    for j in range(6, len(line)):
        v, _ = records[line[:j]]
        actor = (i + j) % 2
        best = "W" if "W" in v else "D" if "D" in v else "L"
        if best != v[int(line[j])]:
            game.append((actor, best, v[int(line[j])]))
    first = next((who for who, z, _ in game if z == "W"), None)
    fall[first] += 1
    wins[first, int(matches[0][7][i])] += 1
print("first forfeited win", fall, wins)
# A lost win can return through the opposing player's next error.
# Attribute each player's last W->D/L only if they never regained a win.
loss = Counter()
lock = Counter()
for i, line in enumerate(matches[0][8:]):
    z = int(matches[0][7][i]) - 1
    last = {}
    for t in range(6, len(line)):
        v, _ = records[line[:t]]
        actor = (t + i) % 2
        if "W" in v and v[int(line[t])] != "W":
            last[actor] = (t, v[int(line[t])])
    lost = [(t, actor) for actor, (t, v) in last.items() if z * (-1) ** actor != 1]
    if lost:
        t, who = min(lost)
        loss[who, 0 if t < 14 else 1 if t < 28 else 2] += 1
    else:
        loss[None, None] += 1
    if z:
        # After this final move from W or D to L, optimal opposition suffices
        # to win, and the observed game never restores a draw to the loser.
        loser = int(z == 1)
        choices = []
        for t in range(6, len(line)):
            if (i + t) % 2 != loser:
                continue
            v, _ = records[line[:t]]
            if set(v) & set("WD") and v[int(line[t])] == "L":
                choices.append(t)
        if choices:
            t = choices[-1]
            lock[loser, 0 if t < 14 else 1 if t < 28 else 2] += 1
        else:
            lock[loser, None] += 1
print("First win never regained", loss)
print("Last drop to loss", lock)

support = read("played.txt")[1:]
choices = read("allocation.txt")[1:]
assert len(choices) == 4
for trial, arm, spent, moves, *counts in choices:
    assert len(moves) == len(support) == len(counts)
    assert abs(float(spent) - 1000 * len(support)) < 2000
    outcome = Counter()
    for (s, v, *_), move in zip(support, moves, strict=True):
        assert v[int(move)] != "X"
        if len(set(v) - {"X"}) > 1:
            value = "W" if "W" in v else "D"
            step = 0 if len(s) < 14 else 1 if len(s) < 28 else 2
            cost = "LDW".index(value) - "LDW".index(v[int(move)])
            outcome[step] += int(cost == 0)
            outcome["cost"] += cost
    print(
        "budget",
        trial,
        arm,
        spent,
        [outcome[i] for i in range(3)],
        sum(outcome[i] for i in range(3)),
        outcome["cost"],
    )

for sample in ("new", "match"):
    c = Counter()
    for source, s, v, d, a, m in read("opening.txt")[1:]:
        if source != sample or len(set(v) - {"X"}) < 2 or m[1] == m[3]:
            continue
        before, after = ["LDW".index(v[int(m[j])]) for j in (1, 3)]
        c["better" if after > before else "worse" if after < before else "same"] += 1
    print(sample, "disagreements", sum(c.values()), c)
