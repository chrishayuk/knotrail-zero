"""Native clock pilot, fixed-work matches and solve-only examination."""

from shared import write, lab, out
import random
import subprocess
import sys
import runpy
import time
import gzip
from pathlib import Path

sys.path.insert(0, "neural")
from player import position, result, play, legal, search
from external import cases, measure, ArenaNet, direct
from functools import lru_cache


def panel():
    d = runpy.run_path("championship2/openings.py")
    seen = d["seen"]
    key = d["key"]
    seen.update(
        key(s)
        for s in Path("work/iii/clock.txt").read_text().splitlines()
        if len(s) == 6
    )
    for p in out.glob("parity*.txt"):
        seen.update(
            key(r.split()[0])
            for r in p.read_text().splitlines()
            if len(r.split()[0]) == 6
        )
    for p in Path("search-study/continuity/results").glob("connect-*.gz"):
        seq = ""
        for r in gzip.open(p, "rt"):
            _, t, a, *_ = r.split()
            seq = ("" if t == "0" else seq) + a
            if t == "5":
                seen.add(key(seq))
    rng = random.Random(686419)
    roots = []
    while len(roots) < 256:
        s = "".join(str(rng.randrange(7)) for _ in range(6))
        if key(s) not in seen:
            seen.add(key(s))
            roots.append(s)
    write("roots.txt", "".join(x + "\n" for x in roots))
    return roots


@lru_cache(None)
def server(arm):
    return subprocess.Popen(
        {
            "original": [
                "target/release/examples/challenge",
                "results/championship/direct.model",
                "0",
                "0",
            ],
            "native": ["work/iii/external"],
            "uct": ["work/iii/control", "ablate", "uct"],
            "old": ["work/iii/control", "ablate", "I"],
            "zero": [lab / "c4"],
        }[arm],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )


def ab(s, n, lo=-2, hi=2):
    r = result(s)
    if r is not None:
        return r
    if not n:
        return 0
    for a in legal(s):
        lo = max(lo, -ab(play(s, a), n - 1, -hi, -lo))
        if lo >= hi:
            break
    return lo


def ask(arm, sims, us, seed, line):
    if arm in ["python", "ab"]:
        s = position(line)
        t = time.process_time()
        a = (
            search(net, [s], sims)[0].choice()
            if arm == "python"
            else max(legal(s), key=lambda a: -ab(play(s, a), 3))
        )
        return a, sims, (time.process_time() - t) * 1e6
    if arm == "original":
        p = server(arm)
        print(seed, line, file=p.stdin, flush=True)
        a, t = p.stdout.readline().split()
        return int(a), 0, float(t)
    native = arm == "native"
    p = server("zero" if isinstance(arm, int) else arm)
    token = arm if isinstance(arm, int) else seed
    print(sims, us, "" if native else token, line, file=p.stdin, flush=True)
    row = p.stdout.readline().split()
    if native and not sims and not us:
        return max(legal(position(line)), key=lambda a: float(row[a + 1])), 0, 0.0
    a, n, t = row
    assert int(n) == sims or us > 0
    return int(a), int(n), float(t)


def match(a, b, n, m, k, ms=0):
    dest = lab / f"g-{a}-{b}-{n}-{m}-{ms}-{k}"
    if not dest.exists():
        rows = []
        for seat in [k % 2, 1 - k % 2]:
            line = roots[k]
            s = position(line)
            used = [0.0, 0.0]
            ticks = []
            while result(s) is None:
                turn = len(ticks)
                side = (turn + seat) % 2
                budget = (
                    max(1, int(ms * 1000 * (1 + turn // 2) - used[side])) if ms else 0
                )
                x, count, cost = ask(
                    (a, b)[side],
                    (n, m)[side],
                    budget,
                    8420000 + 100 * k + seat * 50 + turn,
                    line,
                )
                assert x in legal(s), (a, b, k, line, x)
                used[side] += cost
                ticks.append(f"{count}/{cost:.2f}")
                line += str(x)
                s = play(s, x)
            z = 1 + result(s) * (-1) ** ((len(ticks) + seat) % 2)
            rows.append(
                " ".join(map(str, [a, b, n, m, ms, k, seat, z, line, *ticks])) + "\n"
            )
        dest.with_suffix(".part").write_text("".join(rows))
        dest.with_suffix(".part").replace(dest)
    return dest.read_text()


def clock():
    for arm in ["native", 8, 6, "uct"]:
        ask(arm, 0, 2000, 98, "103")
    allrows = ""
    for ms, count in [(25, 12), (100, 6), (1000, 2)]:
        for k in range(count):
            arms = [8, 6, "uct"]
            random.Random(ms + k).shuffle(arms)
            for a in arms:
                allrows += match(a, "native", 0, 0, k, ms)
                print(ms, k, a, flush=True)
        write(f"clock-{ms}.txt", allrows)
        allrows = ""


def fixed():
    global net
    net = ArenaNet()
    rows = cases()
    lines = [r["moves"] for r in rows]
    py = direct(net, lines)
    assert all(lines)
    for a, n in [
        (8, 0),
        (6, 0),
        (7, 0),
        (0, 0),
        (1, 0),
        (2, 0),
        ("native", 0),
        (8, 100),
        (6, 100),
    ]:
        f = out / f"exam-{a}-{n}.txt"
        moves = (
            list(map(int, f.read_text().strip()))
            if f.exists()
            else [ask(a, n, 0, 0, line)[0] for line in lines]
        )
        print(
            a,
            n,
            measure(moves, rows),
            sum(x != y for x, y in zip(py, moves)),
            flush=True,
        )
        if a == "native":
            assert moves == py
        write(f"exam-{a}-{n}.txt", "".join(map(str, moves)) + "\n")
    data = ""
    for a, b, n, m, count in [
        *((a, "native", 0, 0, 256) for a in [8, 6, 7, 0, 1, 2, "original"]),
        *((a, "uct", 0, 100, 192) for a in [8, 6]),
        (6, 8, 0, 0, 256),
        (6, "original", 0, 0, 128),
        *((a, "ab", 0, 0, 48) for a in [8, 6]),
        *((a, "native", 100, 100, 24) for a in [8, 6, "uct", "old"]),
        (6, 8, 100, 100, 64),
        (6, "old", 100, 100, 64),
        *((a, "python", 100, 100, 4) for a in [8, 6]),
    ]:
        chunk = "".join(match(a, b, n, m, k) for k in range(count))
        print(
            a,
            b,
            n,
            m,
            sum(int(r.split()[7]) for r in chunk.splitlines()) / 4 / count,
            flush=True,
        )
        data += chunk
    write("fixed.gz", gzip.compress(data.encode(), mtime=0))


if __name__ == "__main__":
    roots = panel()
    (clock if "clock" in sys.argv else fixed)()
