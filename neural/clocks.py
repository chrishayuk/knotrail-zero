"""Per-player clocks with full overrun carry within a game. All timings in CPU µs."""

import time
import subprocess
import sys
from player import Node, position, predict, search, legal, play, result
from crossover import panel, OUT, ArenaNet

PAIRS = {1: 64, 5: 64, 10: 128, 25: 32, 100: 16, 1000: 4}
EXTRA = {25: 64, 100: 64, 1000: 16}
WORKERS = 6


def cpu():
    return time.process_time_ns() / 1000


def timed(net, state, budget):
    start = cpu()
    root = Node(state)
    while True:
        path = [root]
        while hasattr(path[-1], "prior"):
            path.append(path[-1].descend())
        leaf = path[-1]
        z = leaf.z
        if z is None:
            p, v = predict(net, [leaf.s])
            z = v[0]
            leaf.expand(p[0])
        for node in reversed(path):
            node.n += 1
            node.w += z
            z = -z
        if cpu() - start >= budget:
            return root.choice(), root.n, cpu() - start


def run(worker, extra=False):
    label = "extended" if extra else "clock"
    net = ArenaNet()
    openings = panel()
    for s in openings[:5]:
        a, count, _ = timed(net, position(s), 5000)
        assert search(net, [position(s)], count)[0].choice() == a
    with (
        subprocess.Popen(
            ["target/release/examples/meter"],
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        ) as p,
        (OUT / f"{label}-{worker}.txt").open("w") as f,
    ):

        def rust(line, budget):
            print(budget, line, file=p.stdin, flush=True)
            m, n, t = p.stdout.readline().split()
            return int(m), int(n), float(t)

        rust(openings[0], 5000)
        for ms in EXTRA if extra else [10, 1, 5, 25, 100, 1000]:
            start, end = (PAIRS[ms], EXTRA[ms]) if extra else (0, PAIRS[ms])
            for i in range(start * 2 + worker, 2 * end, WORKERS):
                line = openings[i // 2]
                s = position(line)
                spent = [0.0, 0.0]
                records = []
                while result(s) is None:
                    side = (i + len(line)) % 2
                    allowed = ms * 1000 * (1 + len(records) // 2) - spent[side]
                    a, n, t = rust(line, allowed) if side else timed(net, s, allowed)
                    assert a in legal(s)
                    spent[side] += t
                    records.append(f"{n}/{t:.2f}")
                    line += str(a)
                    s = play(s, a)
                print(
                    ms,
                    i,
                    line,
                    1 + result(s) * (-1) ** ((i + len(line)) % 2),
                    *records,
                    file=f,
                    flush=True,
                )
    assert p.returncode == 0


if __name__ == "__main__":
    run(int(sys.argv[1]), "--extra" in sys.argv)
