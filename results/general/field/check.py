"""Recount the championship from its moves, and play each move of the new Zero again.
python3 results/general/field/check.py target/release/examples/zero"""
import csv, gzip, subprocess, sys
from collections import defaultdict
from statistics import mean, stdev
HERE = "results/general/field/"


def winner(line):
    """0 or 1, or None for a draw."""
    cells, height = {}, [0] * 7
    for i, x in enumerate(map(int, line)):
        y, who = height[x], i % 2
        assert y < 6
        cells[x, y], height[x] = who, y + 1
        for dx, dy in (1, 0), (0, 1), (1, 1), (1, -1):
            n = 1
            for sign in 1, -1:
                k = 1
                while cells.get((x + sign * k * dx, y + sign * k * dy)) == who:
                    n, k = n + 1, k + 1
            if n >= 4:
                assert i == len(line) - 1, line
                return who
    assert len(line) == 42, line


openings = open(HERE + "openings.txt").read().split()
pairs, asked, total = defaultdict(lambda: defaultdict(list)), [], defaultdict(list)
for r in csv.DictReader(gzip.open(HERE + "games.csv.gz", "rt")):
    seat, won = int(r["player_seat"]), winner(r["moves"])
    score = 0 if won is None else 1 if won == seat else -1
    assert score == int(r["player_result"]) and r["moves"].startswith(r["opening"])
    pairs[r["player"], r["opponent"]][r["opening"]].append(50 + 50 * score)
    if r["player"] == "zero":
        asked += [(r["moves"][:i], r["moves"][i]) for i in range(8, len(r["moves"])) if i % 2 == seat]
for (a, b), games in pairs.items():
    assert list(games) == openings and all(len(p) == 2 for p in games.values())
    pts = [mean(p) for p in games.values()]
    m, d = mean(pts), 1.96 * stdev(pts) / len(pts) ** .5
    total[a].append(m); total[b].append(100 - m)
    print(f"{a} v {b}: {2 * len(pts)} games, {m:.2f}% [{m - d:.2f}, {m + d:.2f}]")
print("mean:", ", ".join(f"{a} {mean(v):.2f}%" for a, v in sorted(total.items(), key=lambda x: -mean(x[1]))))
out = subprocess.run([sys.argv[1], "play", "connect-four", "results/general/official/player.mind"], input="".join(f"0 {s}\n" for s, _ in asked),
                     capture_output=True, text=True, check=True).stdout.split("\n")
same = sum(o.split()[0] == m for o, (_, m) in zip(out, asked))
print(f"{same} of {len(asked)} moves of the new Zero are the same")
assert same == len(asked)
