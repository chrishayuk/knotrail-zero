"""Post-hoc identity analysis of the two 007D refits. No access to positions."""
from collections import Counter
from pathlib import Path
from sys import argv

folder = Path(argv[1]) if len(argv) > 1 else Path("results/handoff-replica")


def table(name, panel):
    path = folder / f"{name}-{panel}.txt"
    for row in path.read_text().splitlines()[1:]:
        yield list(map(int, row.split()))


gains = Counter()
boards = Counter()
losses = Counter()
for panel in range(8):
    lines = list(table("joint", panel))
    assert sum(row[-1] for row in lines) == 3600
    for history, bank, original, entry, frozen, a, b, n in lines:
        if entry:
            for name, ok in [("frozen", frozen), ("a", a), ("b", b)]:
                losses[name] += n * (1 - ok)
        elif a or b:
            group = "both" if a and b else "a_only" if a else "b_only"
            for part, include in [("all", 1), ("beyond_five", 1-bank), ("gen100", original),
                                  ("also_frozen", frozen), (history, 1)]:
                gains[group, part] += include * n
    for entry, frozen, a, b, n in table("clusters", panel):
        # The board calculation works only when neither refit loses any
        # existing strategy. Otherwise an offsetting gain could disappear.
        boards[a-entry, b-entry] += n

print("Lost vs entry", *(losses[m] for m in ["frozen", "a", "b"]))
print("Entry misses recovered by group")
print("group all beyond_five gen100 also_frozen 101 102 103 1 2 3")
for group in ["a_only", "both", "b_only"]:
    print(group, *(gains[group, k] for k in
                    ["all", "beyond_five", "gen100", "also_frozen", 101, 102, 103, 1, 2, 3]))
assert sum(boards.values()) == 4800
if losses["a"] == losses["b"] == 0:
    print("Number of histories gaining on each board")
    print("a b boards")
    for (a, b), n in sorted(boards.items()):
        assert min(a, b) >= 0
        print(a, b, n)
