"""Recount the match from its moves, and play each move of Zero again.
python3 results/general/again/check.py target/release/examples/zero [network]
With "network" each move of the network is asked for again too. That needs the local engine."""
import csv, gzip, subprocess, sys
from collections import defaultdict
from statistics import mean, stdev
HERE = "results/general/again/"
MINDS = {"again": HERE + "player.mind", "official": "results/general/official/player.mind"}


def winner(line):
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


rows = list(csv.DictReader(gzip.open(HERE + "games.csv.gz", "rt")))
openings = open(HERE + "openings.txt").read().split()
events = defaultdict(lambda: defaultdict(list))
asked, theirs = defaultdict(list), []
for r in rows:
    zero, won = int(r["player_seat"]), winner(r["moves"])
    score = 0 if won is None else 1 if won == zero else -1
    assert score == int(r["player_result"]) and r["moves"].startswith(r["opening"])
    events[r["player"], r["opponent"]][r["opening"]].append(50 + 50 * score)
    for i in range(8, len(r["moves"])):
        if i % 2 == zero:
            asked[r["player"]].append((r["moves"][:i], r["moves"][i]))
        elif r["opponent"] == "arena":
            theirs.append((r["moves"][:i], r["moves"][i]))
        elif r["opponent"] == "official":
            asked["official"].append((r["moves"][:i], r["moves"][i]))
for (a, b), games in events.items():
    assert list(games) == openings and all(len(p) == 2 for p in games.values())
    pts = [mean(p) for p in games.values()]
    d = 1.96 * stdev(pts) / len(pts) ** .5
    print(f"{a} v {b}: {2 * len(pts)} games, {mean(pts):.2f}% [{mean(pts) - d:.2f}, {mean(pts) + d:.2f}]")
for a, all in asked.items():
    out = subprocess.run([sys.argv[1], "play", "connect-four", MINDS[a]], input="".join(f"0 {s}\n" for s, _ in all),
                         capture_output=True, text=True, check=True).stdout.split("\n")
    print(f"{a}: {sum(o.split()[0] == m for o, (_, m) in zip(out, all))} of {len(all)} moves are the same")
if "network" in sys.argv:
    sys.path[:0] = ["foundation/cup", "neural"]
    import c
    print(f"network: {sum(str(c.choose('arena', s, 0, 0, 0)[0]) == m for s, m in theirs)} of {len(theirs)} moves are the same")
