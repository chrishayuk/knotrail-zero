"""Warm, single-board process CPU. Excludes model loading, board parsing and IPC."""

from crossover import Player, OUT
from external import cases
from time import process_time
from player import search, position
from statistics import median
import random

lines = random.Random(247006).sample([r["moves"] for r in cases()], 384)
with (OUT / "cost.txt").open("w") as f:
    print("name sims pass calls median_us mean_us", file=f)
    for name, sims in [
        ("pilot", 0),
        ("direct", 0),
        ("guided", 100),
        ("champion", 100),
        ("ARENA", 0),
    ]:
        a = Player(name, sims)

        def one(line):
            if a.proc:
                print(247006, line, file=a.proc.stdin, flush=True)
                move, t = a.proc.stdout.readline().split()
                return int(move), float(t)
            state = position(line)
            start = process_time()
            best = search(a.net, [state], sims)[0].choice()
            return best, (process_time() - start) * 1e6

        for line in lines[:8]:
            one(line)
        for trial in range(3):
            out = [one(line) for line in lines]
            cost = [v for _, v in out]
            if trial == 0:
                first = [c for c, _ in out]
            assert first == [c for c, _ in out]
            print(
                name,
                sims,
                trial,
                len(cost),
                round(median(cost), 3),
                round(sum(cost) / len(cost), 3),
                file=f,
                flush=True,
            )
        a.close()
