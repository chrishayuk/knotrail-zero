"""Independent openings, mirrored duplicates removed. Store full game transcripts."""

import random
import time
import argparse
import subprocess
from pathlib import Path
import torch
from external import LAB, ArenaNet, cases, measure
from player import Network, load, legal, play, result, position, search

OUT = Path("results/crossover")
PILOT = Path("results/challenge")
REFERENCES = Path("results/championship")
SEEDS = (247001, 247002, 247003)


def panel():
    rng = random.Random(247004)

    def key(s):
        return min(position(s), position("".join(str(6 - int(c)) for c in s)))

    seen = {key(s) for s in (PILOT / "openings.txt").read_text().splitlines()[1:]}
    seen.update(
        key("".join(str(int(c) - 1) for c in s))
        for s in (REFERENCES / "openings.txt").read_text().splitlines()[1:]
    )
    seen.update(key(x["moves"]) for x in cases() if x["depth"] == 6)
    lines = []
    while len(lines) < 128:
        s = "".join(str(rng.randrange(7)) for _ in range(6))
        if key(s) not in seen:
            seen.add(key(s))
            lines.append(s)
    return lines


class Player:
    def __init__(self, name, n=0, micros=0):
        self.micros = micros
        self.cpu = 0.0
        self.calls = 0
        self.name = name
        self.n = n
        self.proc = None
        if name == "ARENA":
            self.net = ArenaNet()
            return
        if name in ("direct", "guided", "champion"):
            path = REFERENCES / (name + ".model")
        elif name.split("-")[0] in (
            "original",
            "wide",
            "outcome",
            "targeted",
            "uniform",
            "shallow",
        ):
            path = LAB / f"{name}.model"
        elif name == "pilot":
            path = PILOT / "models/8.model"
        elif name == "mcts":
            path = "plain"
        else:
            kind, seed, g = name.split("-")
            if kind != "K":
                if g == "0":
                    torch.manual_seed(int(seed))
                    self.net = (
                        Network(kind).eval().to(memory_format=torch.channels_last)
                    )
                else:
                    self.net = load(kind, LAB / f"{kind}-{seed}" / f"{g}.npz")
                return
            path = LAB / f"K-{seed}" / f"{g}.model"
        self.proc = subprocess.Popen(
            [
                "target/release/examples/challenge",
                path,
                str(n if not micros else 16),
                str(micros),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )

    def choices(self, lines, ids):
        moves = []
        self.calls += len(lines)
        for i in range(0, len(lines), 96):
            batch = lines[i : i + 96]
            if self.proc:
                p = self.proc
                for idx, s in zip(ids[i : i + 96], batch, strict=True):
                    print(247005000 + 43 * idx + len(s), s, file=p.stdin)
                p.stdin.flush()
                for _ in batch:
                    a, cost = p.stdout.readline().split()
                    moves.append(int(a))
                    self.cpu += float(cost)
            else:
                states = [position(s) for s in batch]
                start = time.process_time()
                if self.micros:
                    for x in states:
                        root = search(
                            self.net,
                            [x],
                            100000,
                            deadline=time.process_time() + self.micros / 1e6,
                        )[0]
                        moves.append(root.choice())
                else:
                    moves.extend(t.choice() for t in search(self.net, states, self.n))
                self.cpu += (time.process_time() - start) * 1e6
        return moves

    def close(self):
        if self.proc:
            self.proc.stdin.close()
            assert self.proc.wait() == 0


def challenge(a, b, starts, f):
    lines = [s for s in starts for _ in range(2)]
    boards = list(map(position, lines))
    outcome = [None] * len(lines)
    for turn in range(6, 42):
        for side, agent in enumerate((a, b)):
            ids = [
                i for i, z in enumerate(outcome) if z is None and (i + turn) % 2 == side
            ]
            moves = agent.choices([lines[i] for i in ids], ids)
            for i, c in zip(ids, moves, strict=True):
                assert c in legal(boards[i])
                boards[i] = play(boards[i], c)
                lines[i] += str(c)
                if (z := result(boards[i])) is not None:
                    outcome[i] = 1 + (-z if side == 0 else z)
    assert None not in outcome
    print(
        a.name,
        a.n,
        b.name,
        b.n,
        *[outcome.count(i) for i in [2, 1, 0]],
        "".join(map(str, outcome)),
        *lines,
        file=f,
        flush=True,
    )
    print(
        a.name, a.n, b.name, b.n, round(50 * sum(outcome) / len(lines), 2), flush=True
    )
    if a.micros or (a.name == "ARENA" and a.n):
        print(
            "cost",
            a.name,
            b.name,
            a.n,
            a.micros,
            a.calls,
            b.calls,
            a.cpu / a.calls,
            b.cpu / b.calls,
            flush=True,
        )
    b.close()


def exam(a, f):
    rows = cases()
    moves = a.choices([r["moves"] for r in rows], range(len(rows)))
    n = measure(moves, rows)
    print(a.name, a.n, n, "".join(map(str, moves)), file=f, flush=True)
    print(a.name, a.n, n, flush=True)


def external():
    with (OUT / "reference-pons.txt").open("w") as f:
        for name, n in [
            ("pilot", 0),
            ("direct", 0),
            ("guided", 100),
            ("champion", 100),
            ("mcts", 100),
            ("ARENA", 0),
        ]:
            a = Player(name, n)
            exam(a, f)
            a.close()
    with (OUT / "reference-games.txt").open("w") as f:
        a = Player("ARENA")
        for name, n in [
            ("pilot", 0),
            ("direct", 0),
            ("guided", 100),
            ("champion", 100),
            ("mcts", 100),
        ]:
            challenge(a, Player(name, n), panel(), f)
        a.close()


def scaled(kind, gen):
    starts = panel()[:96]
    with (
        (OUT / f"{kind}-{gen}-games.txt").open("w") as games,
        (OUT / f"{kind}-{gen}-pons.txt").open("w") as solved,
    ):
        for seed in SEEDS:
            a = Player(f"{kind}-{seed}-{gen}")
            exam(a, solved)
            challenge(a, Player("pilot"), starts, games)
            challenge(a, Player("mcts", 100), starts, games)
            if kind != "K":
                challenge(a, Player(f"K-{seed}-{gen}"), starts, games)
                challenge(a, Player(f"{kind}-{seed}-0"), starts, games)
            a.close()


def matched(sims, micros, target=None):
    starts = panel()[: 32 if sims == 100 else 128]
    label = target or str(sims)
    with (OUT / f"even-{label}-{micros}.txt").open("w") as games:
        for name in [target] if target else ("guided", "champion"):
            challenge(
                Player("ARENA", sims, micros), Player(name, sims, micros), starts, games
            )


def assess_refits():
    roots = [
        s.replace("-", "")
        for source, s, *_ in (
            r.split() for r in (OUT / "opening.txt").read_text().splitlines()
        )
        if source == "new"
    ]
    with (OUT / "range.txt").open("w") as f:
        for seed in SEEDS:
            for mode in (
                "original",
                "wide",
                "outcome",
                "targeted",
                "uniform",
                "shallow",
            ):
                for sims in (0, 100):
                    p = Player(f"{mode}-{seed}", sims)
                    moves = p.choices(roots, range(len(roots)))
                    print(seed, mode, sims, "".join(map(str, moves)), file=f)
                    p.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("external", help="Qualify the frozen reference players")
    sub.add_parser("range", help="Evaluate private single-generation refits")
    scale = sub.add_parser("scaled", help="Evaluate a matched training checkpoint")
    scale.add_argument("kind", choices=("K", "XS", "S"))
    scale.add_argument("generation", type=int, choices=(8, 32))
    match = sub.add_parser(
        "matched", help="Run fixed simulations or the original uncorrected clock"
    )
    match.add_argument("sims", type=int, choices=(0, 16, 100))
    match.add_argument("micros", type=int, choices=(0, 10000))
    match.add_argument("target", nargs="?", choices=("guided", "champion"))
    args = ap.parse_args()
    if args.command == "external":
        external()
    elif args.command == "range":
        assess_refits()
    elif args.command == "scaled":
        scaled(args.kind, args.generation)
    else:
        if bool(args.sims) == bool(args.micros) or bool(args.target) != bool(
            args.micros
        ):
            ap.error(
                "Specify either a simulation count with zero microseconds, or zero simulations with a clock and player"
            )
        matched(args.sims, args.micros, args.target)


if __name__ == "__main__":
    main()
