"""Do the trained policies beat random, and do they improve on initialisation?"""

import random
import sys
import time
import torch
from compare import Agent, DEST, match
from player import legal, position, Network


class Uniform:
    name = "random-0-0-0"

    def __init__(self):
        self.seconds = 0
        self.calls = 0

    def choose(self, lines, ids):
        out = []
        for line, i in zip(lines, ids):
            moves = legal(position(line))
            rng = random.Random(246007000 + i * 43 + len(line))
            t = time.process_time()
            out.append(rng.choice(moves))
            self.seconds += time.process_time() - t
            self.calls += 1
        return out

    def close(self):
        pass

    def cost(self):
        return 1e6 * self.seconds / self.calls


name = sys.argv[1]
with (DEST / f"{name}-control.txt").open("w") as f:
    print("event a b wins draws losses us_a us_b half_points", file=f)
    match(f, "random", Agent(name, 8), Uniform())
    if name != "K":
        initial = Agent(name, 8)
        torch.manual_seed(246001)
        initial.net = Network(name).eval().to(memory_format=torch.channels_last)
        initial.name = f"{name}-0-0-0"
        match(f, "initial", Agent(name, 8), initial)
