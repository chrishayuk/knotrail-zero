"""A second clock reduces the relative cost of the last indivisible simulation."""

import sys
from compare import Agent, DEST, match

name = sys.argv[1]
with (DEST / f"{name}-clock.txt").open("w") as f:
    print("event a b wins draws losses us_a us_b half_points", file=f)
    match(f, "clock", Agent(name, 8, 16, 25000), Agent("K", 8, 16, 25000))
