"""Spend one common CPU budget over all match prefixes. No solver during play."""

from pathlib import Path
import random
import subprocess

root = Path("results/crossover")


def weight(s):
    if len(s) < 14:
        return 1000
    if len(s) < 22:
        return 500
    if len(s) < 28:
        return 250
    return 100


def compare():
    records = (root / "reference-games.txt").read_text().splitlines()
    games = next(r for r in records if r.startswith("ARENA 0 guided 100 ")).split()[8:]
    lines = list(dict.fromkeys(s[:i] for s in games for i in range(6, len(s))))
    budget = 1000 * len(lines)
    with (
        subprocess.Popen(
            ["target/release/examples/meter"],
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        ) as p,
        (root / "allocation.txt").open("w") as f,
    ):
        print("pass arm cpu_us moves simulations", file=f)
        for trial in range(2):
            ids = list(range(len(lines)))
            random.Random(247010 + trial).shuffle(ids)
            for arm in ["uniform", "early"] if trial == 0 else ["early", "uniform"]:
                weights = [1 if arm == "uniform" else weight(s) for s in lines]
                total = sum(weights)
                spent = 0
                running = 0
                choices = [""] * len(lines)
                sims = [0] * len(lines)
                for i in ids:
                    running += weights[i]
                    allowance = running * budget / total - spent
                    print(allowance, lines[i], file=p.stdin, flush=True)
                    c, n, t = p.stdout.readline().split()
                    choices[i] = c
                    sims[i] = int(n)
                    spent += float(t)
                print(trial, arm, spent, "".join(choices), *sims, file=f, flush=True)
    assert p.returncode == 0


if __name__ == "__main__":
    compare()
