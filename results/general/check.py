"""Recount results/general/arena.csv from its moves. python3 results/general/check.py [PLAYER BINARY]

With the binary target/release/examples/zero, every move of Zero is played again too."""
import csv, subprocess, sys
from collections import defaultdict
from statistics import mean, stdev


def play(line):
    """The winner of a complete game, 0 or 1 for who moved first or second, None for a draw."""
    cells, height = {}, [0] * 7
    for i, c in enumerate(map(int, line)):
        x, y, who = c, height[c], i % 2
        assert y < 6
        cells[x, y], height[c] = who, y + 1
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
    return None


rows = list(csv.DictReader(open("results/general/arena.csv")))
pairs, asked = defaultdict(list), []
for r in rows:
    won, zero = play(r["moves"]), 1 - int(r["zero_first"])
    score = 0 if won is None else 1 if won == zero else -1
    assert score == int(r["zero_result"]) and r["moves"].startswith(r["opening"])
    pairs[r["seed"], r["opening"]].append(50 + 50 * score)
    asked += [(r["moves"][:i], r["moves"][i]) for i in range(len(r["opening"]), len(r["moves"])) if i % 2 == zero]
assert all(len(p) == 2 for p in pairs.values())
points = [mean(p) for p in pairs.values()]
d = 1.96 * stdev(points) / len(points) ** .5
print(f"{len(rows)} games, {mean(points):.2f}% [{mean(points) - d:.2f}, {mean(points) + d:.2f}]")
if len(sys.argv) > 1:
    out = subprocess.run([sys.argv[1], "play", "connect-four", "results/general/connect-four.mind"],
                         input="".join(f"0 {a}\n" for a, _ in asked), capture_output=True, text=True, check=True).stdout.split("\n")
    print(f"{sum(o.split()[0] == m for o, (_, m) in zip(out, asked))} of {len(asked)} moves of Zero are the same")
