"""Recheck the direct matches, one game at a time, with the Rust game as referee."""

from pathlib import Path
import subprocess

from player import SIZES, load
from serve import think

if not __debug__:
    raise RuntimeError("Run without -O")
base = Path("results/challenge")
starts = (base / "openings.txt").read_text().splitlines()[1:]


def replay(net, referee, line, neural_turn):
    while True:
        print("1", line, file=referee.stdin, flush=True)
        move, value = referee.stdout.readline().split()
        if move == "end":
            # Rust returns the result from the next mover's perspective.
            return str(1 + int(value) * (1 if neural_turn else -1))
        if neural_turn:
            move = str(think(net, line, 0)["best"])
        line += move
        neural_turn = not neural_turn


for size in SIZES:
    net = load(size, Path(__file__).with_name(size + ".npz"))
    rows = (base / f"{size}-run.txt").read_text().splitlines()
    for event, opponent, model in [
        ("experience", "K-8-0-0", base / "models/8.model"),
        ("reference", "direct-0-0-0", Path("results/championship/direct.model")),
    ]:
        key = f"{event} {size}-8-0-0 {opponent} "
        (expected,) = [r.split()[-1] for r in rows if r.startswith(key)]
        with subprocess.Popen(
            ["target/release/examples/challenge", model, "0", "0"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as p:
            scores = "".join(
                replay(net, p, line, first)
                for line in starts
                for first in (True, False)
            )
        assert p.returncode == 0 and scores == expected, (size, event, scores, expected)
        print(size, event, len(scores), "matched")
