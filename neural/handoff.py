"""Swap one seat's first eight decisions. The opponent plays unchanged."""

from crossover import OUT, Player, panel, challenge


class Seat:
    micros = 0
    n = 0

    def __init__(self, code, players):
        self.name = code
        self.players = players

    def choices(self, lines, ids):
        if not lines:
            return []
        assert len({len(s) for s in lines}) == 1
        policy = self.name[int(len(lines[0]) >= 22)]
        cache, p = self.players[policy]
        need = [i for i, s in enumerate(lines) if s not in cache]
        if need:
            missing = [lines[i] for i in need]
            moves = p.choices(missing, [ids[i] for i in need])
            cache.update(zip(missing, moves, strict=True))
        return [cache[s] for s in lines]

    def close(self):
        pass


def run():
    players = {
        "A": ({}, Player("ARENA")),
        "G": ({}, Player("guided", 100)),
        "T": ({}, Player("guided", 1000)),
    }
    with (OUT / "handoff.txt").open("w") as f:
        starts = panel()
        for a, b in [
            ("AA", "GG"),
            ("AA", "AA"),
            ("GG", "GG"),
            ("AA", "AG"),
            ("GA", "GG"),
            ("AA", "TG"),
        ]:
            challenge(Seat(a, players), Seat(b, players), starts, f)
    for _, p in players.values():
        p.close()


if __name__ == "__main__":
    run()
