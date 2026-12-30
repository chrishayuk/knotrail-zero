"""Independent checks of record provenance, exact challenge answers and resource costs."""

from logbook import load, out, prior
from fetch import Address, names, programs, evaluate
from games import replay
from collections import defaultdict
from rounds import state
from compare import sym
from collisions import margin
from convert import apply
from verify_judgement import board
from diagnostic import population
import numpy as np
import resource
import time
import statistics
import sys


def check():
    banned = set()
    for p in (
        out.parent / "excluded.txt",
        prior.out / "openings.txt",
        prior.out / "repeat.txt",
    ):
        for path in p.read_text().splitlines():
            banned.add(sym(*state(replay(8, bytes.fromhex(path))[0], 1)))
    for path in (out / "starts.txt").read_text().splitlines():
        b, s = replay(8, bytes.fromhex(path))
        key = sym(*state(b, s))
        assert key not in banned
        banned.add(key)
    for tag in ["random", "league"]:
        paths = (out / f"{tag}.txt").read_text().splitlines()
        family = tag + "-families"
        states, _, labels = population(family)
        starts = {}
        for row, pos, label in zip(load(family + ".gz"), states, labels, strict=True):
            _, _, j, t, suffix = row.split()
            path = bytes.fromhex(paths[int(j)])
            tail = bytes.fromhex(suffix)
            assert sorted(tail) == sorted(path[int(t) : int(t) + 7])
            if (j, t) not in starts:
                starts[j, t] = replay(8, [-1 if a == 64 else a for a in path[: int(t)]])
            b, s = starts[j, t]
            for m in tail:
                assert m not in b
                b = apply(b, s, m)
                s = -s
            assert state(b, s) == pos
            assert len(b) == 62 and len(label) == 2
            cur = board(pos)
            assert all(
                np.sign(margin(apply(cur, 1, m), -1)) == v for m, v in label.items()
            )
        print(tag, len(states), len(starts), "paths and labels pass", flush=True)


def cpu():
    def now():
        v = resource.getrusage(resource.RUSAGE_CHILDREN)
        return time.process_time() + v.ru_utime + v.ru_stime

    data = defaultdict(list)
    fields = []
    positions = [
        state(replay(8, bytes.fromhex(q))[0], 1)
        for q in (out / "starts.txt").read_text().splitlines()
    ]
    for k in range(3):
        start = now()
        b = Address(k, positions)
        fields.append((now() - start) / len(positions) * 1e6)
        rules, w = programs(k)
        for i in range(6):
            for arm in np.roll(np.arange(6), i):
                begin = now()
                x = evaluate(b.data, rules[arm])
                y = b.base + np.einsum("ij,j->i", x, w[arm]) / 64
                data[names[arm + 1]].append((now() - begin) / len(positions) * 1e6)
                assert np.isfinite(y).all()
    print("shared", statistics.median(fields))
    for name, v in data.items():
        print(name, round(statistics.median(v), 2))


if __name__ == "__main__":
    if "cpu" in sys.argv:
        cpu()
    else:
        check()
