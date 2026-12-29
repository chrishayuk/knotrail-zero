"""Resumable Championship II comparison against the separately named native opponent."""

import argparse
import csv
from hashlib import sha256
import io
import os
from pathlib import Path
import runpy
import statistics
import subprocess
import sys
import time
import fcntl

sys.path.insert(0, "neural")
from player import position, play, legal, result

ref = runpy.run_path("scripts/cup-audit.py")
prior = Path("results/championship2")
study = Path("search-study/iv")
lab = Path("work/iii")
starts = (prior / "openings.txt").read_text().splitlines()
assert __debug__ and len(starts) == 512 and all(len(x) == 6 for x in starts)
parser = argparse.ArgumentParser()
parser.add_argument(
    "--smoke", action="store_true", help="Two short pairs only in a separate directory"
)
parser.add_argument(
    "--hours",
    type=float,
    default=0,
    help="Stop between pairs after this many wall hours (zero runs to completion)",
)
parser.add_argument(
    "--audit", action="store_true", help="Only inspect the existing panel"
)
args = parser.parse_args()
assert args.hours >= 0
panels = {25: 2} if args.smoke else ref["SIZES"]
root = Path("work/iv") / ("native-check" if args.smoke else "native-championship")
root.mkdir(parents=True, exist_ok=True)
lock = (root / ".lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
end = time.monotonic() + 3600 * args.hours if args.hours else float("inf")
for line in (study / "results/runtime.txt").read_text().splitlines():
    digest, path = line.split()
    assert sha256(Path(path).read_bytes()).hexdigest() == digest
parity = list(csv.DictReader((study / "results/native.csv").open()))
assert len(parity) == 36 and all(
    r["python"] == r["native"] and r["moved"] == "0" for r in parity
)
inputs = [
    lab / "control",
    lab / "external",
    lab / "external.bin",
    prior / "openings.txt",
    Path(__file__),
    study / "results/native.csv",
]
frozen = "".join(
    sha256(f.read_bytes()).hexdigest() + "  " + str(f) + "\n" for f in inputs
)
manifest = root / "inputs.txt"
if manifest.exists():
    assert frozen == manifest.read_text(), (
        "Runtime or reference files changed. Use an independent event."
    )
else:
    assert not args.audit and not list(root.glob("*.pair"))
    manifest.write_text(frozen)


def pair(ms, k):
    return root / f"{ms}-{k}.pair"


def dispatch(engines, side, us, s):
    p = engines[side]
    assert us > 0 and p.stdin and p.stdout
    q = f"0 {us} " + ("0 " if side else "") + s + "\n"
    p.stdin.write(q)
    p.stdin.flush()
    a, count, duration = p.stdout.readline().split()
    return int(a), int(count), float(duration)


def duel(engines, ms, k):
    records = []
    for i in [2 * k, 2 * k + 1]:
        line = starts[k]
        state = position(line)
        used = [0.0, 0.0]
        turns = []
        while result(state) is None:
            side = (i + len(turns)) % 2
            credit = 1000 * ms * (1 + len(turns) // 2) - used[side]
            a, count, duration = dispatch(engines, side, max(1.0, credit), line)
            assert a in legal(state)
            used[side] += duration
            line += str(a)
            state = play(state, a)
            turns.append(f"{count}/{duration:.2f}")
        z = 1 + result(state) * (-1) ** ((i + len(turns)) % 2)
        records.append(" ".join(map(str, [ms, i, line, z, *turns])) + "\n")
    return "".join(records)


def collect():
    with (
        subprocess.Popen(
            [lab / "external"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        ) as net,
        subprocess.Popen(
            [lab / "control", "ablate", "II"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as zero,
    ):
        engines = [net, zero]
        for side in [0, 1]:
            dispatch(engines, side, 5000, "103")
        for k in range(max(panels.values())):
            eligible = [m for m, n in panels.items() if k < n]
            p = k % len(eligible)
            for ms in eligible[p:] + eligible[:p]:
                if time.monotonic() >= end or (root / "pause").exists():
                    return
                path = pair(ms, k)
                if path.exists():
                    data = path.read_text()
                else:
                    data = duel(engines, ms, k)
                assert len(data.splitlines()) == 2
                ref["clock"](data, ms, starts, 2 * k)
                if not path.exists():
                    tmp = path.with_suffix(".new")
                    tmp.write_text(data)
                    os.replace(tmp, path)
            print("audited block", k, flush=True)


def report():
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        "ms pairs points lo hi diff_python d_lo d_hi zero_us arena_us".split()
    )
    for ms, n in panels.items():
        count = sum(pair(ms, k).exists() for k in range(n))
        print(ms, count, "of", n, "pairs")
        if count != n:
            continue
        text = "".join(pair(ms, k).read_text() for k in range(n))
        pts, _, us = ref["clock"](text, ms, starts)
        assert len(pts) == 2 * n
        new = ref["score"](pts)
        old = ref["score"](
            ref["clock"]((prior / f"games-{ms}.txt").read_text(), ms, starts)[0]
        )[:n]
        writer.writerow(
            [
                ms,
                n,
                *ref["interval"](new),
                *ref["interval"]([a - b for a, b in zip(new, old, strict=True)]),
                *[round(statistics.mean(x), 3) for x in reversed(us)],
            ]
        )
    (root / "summary.csv").write_text(buf.getvalue())


if not args.audit:
    collect()
report()
