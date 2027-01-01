"""Generate autonomous labels in restartable, individually seeded blocks."""

import sys
import time
from functools import lru_cache
from pathlib import Path
from random import Random

sys.path.insert(0, "foundation/two")
from world import (
    choose,
    moves,
    advance,
    outcome,
    sample,
    context,
    exclusions,
    load,
    write,
    key,
    replay,
)

lab = Path("work/night")
foundation = Path("foundation/two/results")
games = "co"
blocks = 24
size = 64
histories = 6


def initial(g):
    seen, blocked = exclusions(g)
    previous = load(foundation / f"{g}-boards.json")
    for p in previous["starts"] + previous["ends"]:
        seen.add(key(g, replay(g, p)))
    if g == "c":
        for line in Path("work/long/starts.txt").read_text().splitlines():
            seen.add(key(g, replay(g, tuple(map(int, line)))))
    for h in range(3):
        for panel in load(foundation / f"{g}{h}.gz").values():
            for row in panel["rows"]:
                seen.add(key(g, replay(g, bytes.fromhex(row["id"]))))
    return seen, blocked


@lru_cache(120000)
def direct(g, b, p, k):
    return choose(g, b, p, k)


def follow(g, b, p, k, other, tape):
    rng = Random(tape)
    side = 1
    while legal := moves(g, b):
        who = k if side == 1 else other
        m = direct(g, b, p, who) if who < 2 else rng.choice(legal)
        b = advance(g, b, m)
        p += (m,)
        side = -side
    return side * outcome(g, b)


def pair(g, b, p, rng):
    y = []
    for opponent in range(6):
        tape = rng.getrandbits(64)
        y.extend(follow(g, b, p, k, opponent, tape) for k in [0, 1])
    return y


def example(g, rng, seen, blocked):
    while True:
        mode = "teach"
        if rng.randrange(5) == 0:
            mode = rng.randrange(31, 36) if g == "c" else rng.randrange(49, 54)
        p, b = sample(g, rng, seen, blocked, mode)
        proposals = [direct(g, b, p, k) for k in range(2)]
        if proposals[0] == proposals[1]:
            continue
        seen.add(key(g, b))
        return dict(
            id=bytes(p).hex(),
            actions=proposals,
            features=context(g, b, p, proposals),
            outcomes=pair(g, b, p, rng),
        )


def file(g, h, j):
    return lab / f"{g}{h}-{j:02}.gz"


def remember(g, seen, rows):
    for row in rows:
        b = replay(g, bytes.fromhex(row["id"]))
        ident = key(g, b)
        assert ident not in seen
        seen.add(ident)


if __name__ == "__main__":
    reserve = {g: initial(g) for g in games}
    for h in range(histories):
        for j in range(blocks):
            for g in games:
                f = file(g, h, j)
                seen, blocked = reserve[g]
                if f.exists():
                    rows = load(f)
                    assert len(rows) == size
                    remember(g, seen, rows)
                    continue
                rng = Random(9310000 + 1000 * games.index(g) + 100 * h + j)
                start = time.monotonic()
                rows = [example(g, rng, seen, blocked) for _ in range(size)]
                write(f, rows)
                print(f, round(time.monotonic() - start, 2), flush=True)
