"""Secondary fixed-work controls on the Championship II panel. No CPU claims."""

import subprocess
from io import StringIO
from pathlib import Path
from cup2 import BIN, panel
from crossover import Player, challenge
from external import ArenaNet, cases, direct

root = Path("work/ii/controls")
root.mkdir(exist_ok=True, parents=True)
net = ArenaNet()
actions = "".join(map(str, direct(net, [p["moves"] for p in cases()])))
assert actions == Path("work/crossover/ARENA.moves").read_text().strip()
(root / "arena-actions.txt").write_text(actions + "\n")
for kind, sims, n in [("direct", 0, 0), ("guided", 100, 0), ("guided", 16, 16)]:
    for era in (1, 3):
        if era == 3 and kind == "direct":
            continue  # Already in cup2.
        dest = root / f"{era}-{kind}-{sims}-{n}.txt"
        if dest.exists():
            continue
        if era == 1:
            zero = Player(kind, sims)
        else:
            zero = Player.__new__(Player)
            zero.n, zero.micros, zero.cpu, zero.calls = sims, 0, 0, 0
            zero.name = kind
            zero.proc = subprocess.Popen(
                [BIN, kind, str(sims)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )
        out = StringIO()
        try:
            challenge(Player("ARENA", n), zero, panel(), out)
        finally:
            zero.close()
        dest.write_text(out.getvalue())
