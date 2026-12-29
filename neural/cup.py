"""Frozen-player championship. One CPU clock per player. Resume at completed pairs."""

from pathlib import Path
from multiprocessing import get_context
import argparse
import random
import subprocess
import time
from hashlib import sha256

ROOT = Path("results/clock-cup")
SIZES = {25: 256, 100: 512, 250: 512, 500: 512, 1000: 512}


def panel():
    data = (ROOT / "openings.txt").read_bytes()
    assert (
        sha256(data).hexdigest()
        == "fd043b07834b4252818f70f16e77d7dccb7f90921f2e36ad816bf0ffc9494962"
    )
    return data.decode().splitlines()


def check():
    if not __debug__:
        raise RuntimeError("Run without -O")
    for row in (ROOT / "protocol.sha256").read_text().splitlines():
        digest, path = row.split(maxsplit=1)
        assert sha256(Path(path).read_bytes()).hexdigest() == digest, path


def guided(line, micros):
    print(micros, line, file=meter.stdin, flush=True)
    m, n, t = meter.stdout.readline().split()
    return int(m), int(n), float(t)


def prepare():
    global meter, net, clocks
    import clocks
    from external import ArenaNet

    net = ArenaNet()
    meter = subprocess.Popen(
        ["target/release/examples/meter"],
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    for s in panel()[:5]:
        a, n, _ = clocks.timed(net, clocks.position(s), 5000)
        assert clocks.search(net, [clocks.position(s)], n)[0].choice() == a
        guided(s, 5000)


def pair(task):
    ms, k, start = task
    lines = []
    # Alternate order without changing game identities. Zero moves first in odd games.
    for colour in [k % 2, 1 - k % 2]:
        s = clocks.position(start)
        line = start
        used = [0.0, 0.0]
        moves = []
        while clocks.result(s) is None:
            side = (colour + len(moves)) % 2
            budget = ms * 1000 * (1 + len(moves) // 2) - used[side]
            c, n, t = guided(line, budget) if side else clocks.timed(net, s, budget)
            assert c in clocks.legal(s) and n > 0 and t > 0
            used[side] += t
            moves.append(f"{n}/{t:.2f}")
            line += str(c)
            s = clocks.play(s, c)
        arena = 1 + clocks.result(s) * (-1) ** ((colour + len(moves)) % 2)
        lines.append(" ".join(map(str, [ms, 2 * k + colour, line, arena, *moves])))
    return ms, k, "\n".join(sorted(lines, key=lambda r: int(r.split()[1]))) + "\n"


def run(workers, dest):
    starts = panel()
    dest.mkdir(exist_ok=True, parents=True)
    # Shuffle within each round of 32 openings to distribute transient load.
    rng = random.Random(247021)
    tasks = []
    for first in range(0, 512, 32):
        block = [
            (ms, k, starts[k])
            for ms, n in SIZES.items()
            for k in range(first, min(n, first + 32))
        ]
        rng.shuffle(block)
        tasks.extend(block)

    def path(ms, k):
        return dest / f"{ms}-{k}.pair"

    todo = [task for task in tasks if not path(*task[:2]).exists()]
    print("Pairs remaining", len(todo), flush=True)
    start = time.monotonic()
    if todo:
        with get_context("spawn").Pool(workers, initializer=prepare) as pool:
            for i, (ms, k, body) in enumerate(pool.imap_unordered(pair, todo), 1):
                target = path(ms, k)
                assert not target.exists()
                tmp = target.with_suffix(".tmp")
                tmp.write_text(body)
                tmp.replace(target)
                if i % 16 == 0 or i == 1:
                    print(
                        i,
                        "of",
                        len(todo),
                        round(time.monotonic() - start, 1),
                        "seconds",
                        flush=True,
                    )
    for ms, count in SIZES.items():
        write(
            dest / f"games-{ms}.txt",
            "".join(path(ms, k).read_text() for k in range(count)),
        )


def write(p, body):
    if p.exists():
        assert p.read_text() == body
    else:
        p.write_text(body)


def direct(dest):
    from crossover import Player, challenge
    from io import StringIO

    net, zero = Player("ARENA"), Player("direct")
    out = StringIO()
    try:
        challenge(net, zero, panel(), out)
    finally:
        zero.close()
    write(dest / "games-direct.txt", out.getvalue())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    check()
    args.destination.mkdir(parents=True, exist_ok=True)
    # Fail on missing dependencies before spawning workers.
    from external import ArenaNet

    ArenaNet()
    direct(args.destination)
    run(args.workers, args.destination)
