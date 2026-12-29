"""Screen search-assisted learning at the first opponent rung on 16 paired openings."""

from compare import Agent, DEST, match
import sys

name, g = sys.argv[1], int(sys.argv[2])
out = DEST / f"{name}-search.txt"
with out.open("w" if g == 2 else "a") as f:
    if g == 2:
        print("event a b wins draws losses us_a us_b half_points", file=f)
    match(f, "curve", Agent(name, g, 16), Agent("plain", 0, 100), pairs=16)
