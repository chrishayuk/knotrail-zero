"""Paired native dispatch. Same clocks as the six-arm experiment."""

from pathlib import Path
import subprocess
import runpy
import sys
import statistics
import os
import time

sys.path.insert(0, "neural")
from player import position, play, legal, result

lab = Path("work/iii")
root = Path("search-study/iii/records/native")
assert (root / "check.json").is_file()
parser = runpy.run_path("scripts/cup-audit.py")
starts = (lab / "clock.txt").read_text().splitlines()[:96]
ms = int(sys.argv[1])
n = int(sys.argv[2])
arm = sys.argv[3] if len(sys.argv) > 3 else "II"
assert arm in {"uct", "II"}
suffix = "-uct" if arm == "uct" else ""
with (
    subprocess.Popen(
        [lab / "external"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as arena,
    subprocess.Popen(
        [lab / "control", "ablate", arm],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as zero,
):

    def act(side, us, s, seed=0):
        p = zero if side else arena
        print("0", us, f"{seed} " + s if side else s, file=p.stdin, flush=True)
        a, m, t = p.stdout.readline().split()
        return int(a), int(m), float(t)

    for side in [0, 1]:
        act(side, 5000, "103")
    games = []
    for i in range(2 * n):
        f = lab / f"native{suffix}-{ms}-{i}.txt"
        if not f.exists():
            if i % 2 == 0 and time.time() >= float(os.environ.get("NATIVE_END", "inf")):
                break
            s = starts[i // 2]
            x = position(s)
            used = [0.0, 0.0]
            costs = []
            while result(x) is None:
                side = (i + len(costs)) % 2
                seed = (
                    42100000 + (i // 2) * 100 + (i % 2) * 50 + len(costs)
                    if arm == "uct"
                    else 0
                )
                a, m, t = act(
                    side, 1000 * ms * (1 + len(costs) // 2) - used[side], s, seed
                )
                assert a in legal(x)
                x = play(x, a)
                s += str(a)
                used[side] += t
                costs.append(f"{m}/{t:.2f}")
            z = 1 + result(x) * (-1) ** ((i + len(costs)) % 2)
            f.write_text(" ".join(map(str, [ms, i, s, z, *costs])) + "\n")
        games.append(f.read_text())
    arena.stdin.close()
    zero.stdin.close()
assert len(games) >= 4 and len(games) % 2 == 0
text = "".join(games)
pts, cnt, cost = parser["clock"](text, ms, starts)
(root / f"games{suffix}-{ms}.txt").write_text(text)
print(
    ms,
    parser["interval"](parser["score"](pts)),
    list(map(statistics.mean, cost)),
    list(map(statistics.median, cnt)),
)
