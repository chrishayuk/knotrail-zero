"""Paired games. Rust subprocess owns Zero and plain MCTS. Neural opponent is external."""

import argparse
import os
import random
import subprocess
import time
from pathlib import Path
from player import load, position, search, result, legal, play

ROOT = Path(os.getenv("ZERO_LAB", "work/neural"))
DEST = Path(os.getenv("ZERO_SCORES", "results/challenge"))
SIZES = ("XS", "S", "M")


def training(name):
    return ROOT / (name + "-budget" if name in ("XS", "S") else name)


def budget(name):
    log = training(name).with_suffix(".log")
    rows = log.read_text().splitlines()[1:]
    return max(
        int(r.split()[0])
        for r in rows
        if float(r.split()[2 if name == "K" else 5]) <= 60
    )


def openings():
    rng = random.Random(246002)

    def identity(line):
        x = position(line)
        y = position("".join(str(6 - int(c)) for c in line))
        return min(x, y)

    past = Path("results/championship/openings.txt").read_text().splitlines()[1:]
    seen = {identity("".join(str(int(c) - 1) for c in line)) for line in past}
    lines = []
    while len(lines) < 48:
        line = "".join(str(rng.randrange(7)) for _ in range(6))
        if identity(line) in seen:
            continue
        seen.add(identity(line))
        lines.append(line)
    return lines


class Agent:
    def __init__(self, name, gen, sims=0, us=0):
        self.sims, self.us = sims, us
        self.seconds = self.calls = 0
        self.name = f"{name}-{gen}-{sims}-{us}"
        self.process = None
        if name in SIZES:
            self.net = load(name, training(name) / f"{gen}.npz")
            search(self.net, [(0, 0)], 2)
        else:
            if name == "plain":
                path = "plain"
            elif name == "K":
                path = training(name) / f"{gen}.model"
            else:
                path = f"results/championship/{name}.model"
            self.process = subprocess.Popen(
                ["target/release/examples/challenge", path, str(sims), str(us)],
                text=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )

    def choose(self, lines, ids):
        self.calls += len(lines)
        if self.process:
            p = self.process
            p.stdin.write(
                "".join(
                    f"{246003000 + idx * 43 + len(line)} {line}\n"
                    for idx, line in zip(ids, lines)
                )
            )
            p.stdin.flush()
            out = []
            for line in lines:
                a, t = p.stdout.readline().split()
                self.seconds += float(t) * 1e-6
                out.append(int(a))
            return out
        states = [position(s) for s in lines]
        start = time.process_time()
        if self.us:
            out = [
                search(
                    self.net, [s], 100000, deadline=time.process_time() + self.us * 1e-6
                )[0].choice()
                for s in states
            ]
        else:
            out = [r.choice() for r in search(self.net, states, self.sims)]
        self.seconds += time.process_time() - start
        return out

    def close(self):
        if self.process:
            self.process.stdin.close()
            assert self.process.wait() == 0

    def cost(self):
        return round(1e6 * self.seconds / self.calls, 3)


def match(f, kind, a, b, pairs=48):
    games = {
        i: line
        for i, line in enumerate(x for x in openings()[:pairs] for _ in range(2))
    }
    scores = [None] * len(games)
    try:
        while games:
            step = len(next(iter(games.values())))
            for side, agent in enumerate([a, b]):
                ids = [
                    i
                    for i, line in games.items()
                    if len(line) == step and (i + step) % 2 == side
                ]
                if not ids:
                    continue
                moves = agent.choose([games[i] for i in ids], ids)
                for i, col in zip(ids, moves):
                    assert col in legal(position(games[i]))
                    games[i] += str(col)
                    z = result(position(games[i]))
                    if z is not None:
                        scores[i] = 1 + (-z if side == 0 else z)
                        del games[i]
        digits = "".join(str(x) for x in scores)
        print(
            kind,
            a.name,
            b.name,
            scores.count(2),
            scores.count(1),
            scores.count(0),
            a.cost(),
            b.cost(),
            digits,
            file=f,
            flush=True,
        )
    finally:
        a.close()
        b.close()


def run(name, f):
    print("event a b wins draws losses us_a us_b half_points", file=f, flush=True)
    for g in [2, 4, 6, 8]:
        for n in [100, 300, 1000]:
            match(f, "curve", Agent(name, g), Agent("plain", 0, n))
    if name == "K":
        return
    for g, h, kind in [(8, 8, "experience"), (budget(name), budget("K"), "compute")]:
        for sims in [0, 16]:
            match(f, kind, Agent(name, g, sims), Agent("K", h, sims))
    match(f, "time", Agent(name, 8, 16, 5000), Agent("K", 8, 16, 5000))
    match(f, "reference", Agent(name, 8), Agent("direct", 0))
    match(f, "reference", Agent(name, 8, 16), Agent("guided", 0, 16))


def examine(name, f):
    # Direct strategy classification across all defences, memoised by board.
    tests = [
        r.split()
        for r in Path("results/tournament/endgames.txt").read_text().splitlines()[1:]
    ]
    roots = ["".join(str(int(c) - 1) for c in s) for s, _, _ in tests]
    print("generation correct consequential guarantees identities moves", file=f)
    for gen in [2, 4, 6, 8]:
        a = Agent(name, gen)
        choices = a.choose(roots, range(len(roots)))
        cache = {position(s): move for s, move in zip(roots, choices)}

        def wins(line):
            x = position(line)
            if x not in cache:
                cache[x] = a.choose([line], [0])[0]
            c = cache[x]
            y = play(x, c)
            if result(y) is not None:
                return result(y) == -1
            for d in legal(y):
                child = play(y, d)
                if result(child) is not None or not wins(line + str(c) + str(d)):
                    return False
            return True

        correct = hard = 0
        bits = ""
        for line, (_, z, mask), c in zip(roots, tests, choices):
            ok = int(mask) >> c & 1
            correct += ok
            hard += ok * (int(mask).bit_count() < len(legal(position(line))))
            if z == "1":
                bits += str(int(wins(line)))
        a.close()
        print(
            gen,
            correct,
            hard,
            bits.count("1"),
            bits,
            "".join(str(c + 1) for c in choices),
            file=f,
            flush=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=["K", *SIZES])
    name = parser.parse_args().name
    for action in [examine, run]:
        with (DEST / f"{name}-{action.__name__}.txt").open("w") as f:
            action(name, f)
