"""Independent post-game assessment. No import from the learner."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import subprocess

lab = Path("work/crossover")
root = Path("results/zero-iii")
assert (
    sha256((lab / "7x6.book").read_bytes()).hexdigest()
    == "f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53"
)
games = Path("results/clock-cup/games-direct.txt").read_text().split()[8:]
prefixes = list(dict.fromkeys(g[:i] for g in games for i in range(6, len(g))))
print(len(games), len(prefixes), flush=True)


def solve(chunk):
    seq = ["".join(str(int(c) + 1) for c in s) for s in chunk]
    r = subprocess.run(
        ["./pons", "-w", "-a"],
        cwd=lab,
        text=True,
        input="\n".join(seq) + "\n",
        capture_output=True,
        check=True,
    )
    out = []
    for expected, row in zip(seq, r.stdout.splitlines(), strict=True):
        key, *scores = row.split()
        assert expected == key and len(scores) == 7
        out.append(
            "".join(
                "X" if x == -1000 else "LDW"[1 + (x > 0) - (x < 0)]
                for x in map(int, scores)
            )
        )
    return out


with ThreadPoolExecutor(6) as pool:
    blocks = list(
        pool.map(solve, [prefixes[i : i + 512] for i in range(0, len(prefixes), 512)])
    )
output = "".join(
    s + " " + v + "\n"
    for s, v in zip(prefixes, [x for b in blocks for x in b], strict=True)
)
path = root / "referee.txt"
if path.exists():
    assert output == path.read_text()
else:
    path.write_text(output)
