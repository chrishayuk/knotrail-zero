"""Run Championship II with the original Clock Cup's paired game driver."""
import argparse
import subprocess
from pathlib import Path
from io import StringIO
import cup

ROOT = Path("results/championship2")
BIN = Path("championship2/target/release/zero-iii")


def panel():
    return (ROOT / "openings.txt").read_text().splitlines()


def prepare():
    import clocks
    from external import ArenaNet

    cup.clocks = clocks
    cup.net = ArenaNet()
    cup.meter = subprocess.Popen([BIN, "meter"], text=True, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE)
    for s in panel()[:5]:
        a, n, _ = clocks.timed(cup.net, clocks.position(s), 5000)
        assert clocks.search(cup.net, [clocks.position(s)], n)[0].choice() == a
        cup.guided(s, 5000)


def direct(dest):
    from crossover import Player, challenge

    zero = Player.__new__(Player)
    zero.n = zero.micros = zero.calls = zero.cpu = 0
    zero.name = "direct"
    zero.proc = subprocess.Popen([BIN, "direct"], text=True, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE)
    out = StringIO()
    try:
        challenge(Player("ARENA"), zero, panel(), out)
    finally:
        zero.close()
    cup.write(dest / "games-direct.txt", out.getvalue())


# The spawn worker imports this module before calling its initializer.
cup.ROOT = ROOT
cup.panel = panel
cup.prepare = prepare

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination", type=Path)
    p.add_argument("--workers", type=int, default=12)
    args = p.parse_args()
    cup.check()
    args.destination.mkdir(exist_ok=True, parents=True)
    direct(args.destination)
    prepare()
    cup.meter.stdin.close()
    assert cup.meter.wait() == 0
    cup.run(args.workers, args.destination)
