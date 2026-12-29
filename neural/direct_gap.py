"""Post-game comparison of both direct policies on identical Clock Cup boards."""

from pathlib import Path
from collections import Counter
from crossover import Player

root = Path("results/zero-iii")
cup = Path("results/clock-cup/games-direct.txt").read_text().split()
labels = dict(r.split() for r in (root / "referee.txt").read_text().splitlines())
levels = dict(zip("XLDW", range(-1, 3)))
boards = list(labels)


def play():
    players = [Player("direct"), Player("ARENA")]
    try:
        actions = [p.choices(boards, range(len(boards))) for p in players]
    finally:
        for p in players:
            p.close()
    data = "".join(f"{s} {z} {a}\n" for s, z, a in zip(boards, *actions, strict=True))
    path = root / "choices.txt"
    if path.exists():
        assert path.read_text() == data
    else:
        path.write_text(data)


def audit():
    actions = {
        s: (int(z), int(a))
        for s, z, a in (
            r.split() for r in (root / "choices.txt").read_text().splitlines()
        )
    }
    assert list(actions) == boards
    values = {s: [levels[x] for x in labels[s]] for s in boards}
    games = cup[8:]
    assert len(games) == 1024 and boards == list(
        dict.fromkeys(g[:i] for g in games for i in range(6, len(g)))
    )
    for lo, hi in [(6, 14), (14, 28), (28, 42), (6, 42)]:
        group = [
            s for s in boards if lo <= len(s) < hi and len(set(labels[s]) - {"X"}) > 1
        ]
        outcomes = Counter(
            tuple(values[s][a] == max(values[s]) for a in actions[s]) for s in group
        )
        print(lo, hi, len(group), outcomes)
        for j in range(2):
            print(
                "correct",
                sum(count for key, count in outcomes.items() if key[j]),
                "regrets",
                Counter(max(values[s]) - values[s][actions[s][j]] for s in group),
            )
    losses = Counter()
    net = 0
    for i, g in enumerate(games):
        start = max(values[g[:6]])
        acc = 0
        for t in range(6, len(g)):
            s = g[:t]
            who = 1 - (t + i) % 2  # 0 = Zero
            move = actions[s][who]
            assert int(g[t]) == move, (s, move, g[t])
            reached = values[s][move]
            assert reached >= 0
            assert reached == (
                2 - max(values[g[: t + 1]])
                if t + 1 < len(g)
                else (int(cup[7][i]) if who else 2 - int(cup[7][i]))
            )
            loss = max(values[s]) - reached
            losses[who, 0 if t < 14 else 1 if t < 28 else 2] += loss / 2
            acc += loss if who else -loss
        expected = start if i % 2 == 0 else 2 - start
        assert expected - acc == int(cup[7][i])
        net -= acc / 2
    print("Points conceded", losses, net)
    assert net == len(games) / 2 - sum(1 - int(z) / 2 for z in cup[7])


if __name__ == "__main__":
    import sys

    if "--replay" in sys.argv:
        play()
    audit()
