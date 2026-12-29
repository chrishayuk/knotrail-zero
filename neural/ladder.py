"""Additional simulation rungs, and longer equal-experience curves where available."""

import sys
from compare import Agent, DEST, match

name = sys.argv[1]
with (DEST / f"{name}-ladder.txt").open("w") as f:
    print("event a b wins draws losses us_a us_b half_points", file=f)
    for g in [2, 4, 6, 8]:
        for budget in [300, 1000]:
            match(f, "curve", Agent(name, g, 16), Agent("plain", 0, budget), pairs=16)
    if name in ("K", "XS"):
        for g in [16, 24, 30]:
            for budget in [100, 300, 1000]:
                for sims in [0, 16]:
                    match(
                        f,
                        "extended",
                        Agent(name, g, sims),
                        Agent("plain", 0, budget),
                        pairs=16 if sims else 48,
                    )
