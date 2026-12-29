"""One sequential match worker. Each subprocess waits while the opponent runs."""

from pathlib import Path
import sys
import subprocess
import time
import random
import os
from statistics import mean, median
import runpy
import csv

base = Path("work/iii")
dest = base / "pairs"
record = Path("search-study/iii/records")
arms = "uct neutral policy evaluation I II".split()
modes = ["s16", "s100", "t25", "t1000"]


def start_panel():
    s = (base / "clock.txt").read_text().splitlines()[:96]
    assert len(set(s)) == 96
    return s


def path(mode, k, arm):
    return dest / f"{mode}-{k}-{arm}"


def collect(extra=False):
    sys.path.insert(0, "neural")
    import clocks
    from external import ArenaNet
    from player import position, play, result, legal, search
    import torch

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    net = ArenaNet()
    assert all(x.device.type == "cpu" for x in net.w.values())
    dest.mkdir(exist_ok=True)
    panel = start_panel()
    active = ["II", "uct"] if extra else arms
    processes = {
        a: subprocess.Popen(
            [str(base / "control"), "ablate", a],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        for a in active
    }

    def ask(arm, sims, budget, seed, line):
        proc = processes[arm]
        print(sims, budget, seed, line, file=proc.stdin, flush=True)
        a, n, t = proc.stdout.readline().split()
        return int(a), int(n), float(t)

    def pair(arm, k, mode):
        text = {}
        sims = int(mode[1:]) if mode[0] == "s" else 0
        us = 0 if sims else 1000 * int(mode[1:])
        for colour in (k % 2, 1 - k % 2):
            line = panel[k]
            s = position(line)
            used = [0.0, 0.0]
            turns = []
            while result(s) is None:
                turn = len(turns)
                side = (colour + turn) % 2
                budget = us * (1 + turn // 2) - used[side]
                if side:
                    a, n, t = ask(
                        arm, sims, budget, 42100000 + k * 100 + colour * 50 + turn, line
                    )
                elif sims:
                    start = clocks.cpu()
                    root = search(net, [s], sims)[0]
                    a, n = root.choice(), root.n
                    t = clocks.cpu() - start
                else:
                    a, n, t = clocks.timed(net, s, budget)
                assert a in legal(s) and n >= 1 and t > 0
                assert not sims or n == sims
                used[side] += t
                turns.append(f"{n}/{t:.2f}")
                line += str(a)
                s = play(s, a)
            z = 1 + result(s) * (-1) ** ((colour + len(turns)) % 2)
            text[colour] = (
                " ".join(map(str, [mode[1:], 2 * k + colour, line, z, *turns])) + "\n"
            )
        return text[0] + text[1]

    try:
        for a in active:
            ask(a, 100, 0, 0, "103")
        clocks.timed(net, position("103"), 5000)
        rng = random.Random(291228)
        for k in range(32, 48) if extra else range(32):
            batch = [
                (mode, j, arm)
                for j in range(4 * k, min(4 * k + 4, 96))
                for mode in modes[:3]
                for arm in arms
            ]
            rng.shuffle(batch)
            high = [("t1000", k, a) for a in active]
            rng.shuffle(high)
            for mode, j, arm in batch + high:
                p = path(mode, j, arm)
                if p.exists():
                    continue
                if (base / "stop-clock").exists() or time.time() >= float(
                    os.environ.get("CLOCK_END", "inf")
                ):
                    return
                tmp = p.with_suffix(".tmp")
                tmp.write_text(pair(arm, j, mode))
                tmp.replace(p)
            print(time.asctime(), k + 1, "blocks completed", flush=True)
    finally:
        for proc in processes.values():
            proc.stdin.close()
            assert proc.wait() == 0


def audit(saved):
    ref = runpy.run_path("scripts/cup-audit.py")
    rec = record / "controls"
    rec.mkdir(parents=True, exist_ok=True)
    if saved:
        panel = (rec / "openings.txt").read_text().splitlines()
    else:
        panel = start_panel()
        (rec / "openings.txt").write_text("\n".join(panel) + "\n")
    results = []
    contrasts = []
    for mode in modes:
        if saved:
            n = len((rec / f"{mode}-II.txt").read_text().splitlines()) // 2
        else:
            n = next(
                (
                    i
                    for i in range(97)
                    if not all(path(mode, i, a).exists() for a in arms)
                )
            )
        if n < 2:
            continue
        data = {}
        for arm in arms:
            p = rec / f"{mode}-{arm}.txt"
            if not saved:
                p.write_text("".join(path(mode, i, arm).read_text() for i in range(n)))
            body = p.read_text()
            if mode[0] == "t":
                points, counts, costs = ref["clock"](body, int(mode[1:]), panel)
            else:
                counts, costs = [[], []], [[], []]
                points = []
                for i, row in enumerate(body.splitlines()):
                    limit, j, line, z, *moves = row.split()
                    assert (
                        limit == mode[1:]
                        and i == int(j)
                        and len(moves) == len(line) - 6
                    )
                    points.append(ref["check_game"](i, line, int(z), panel))
                    for t, mv in enumerate(moves):
                        num, us = mv.split("/")
                        assert num == limit and float(us) > 0
                        side = (i + t) % 2
                        counts[side].append(int(num))
                        costs[side].append(float(us))
            assert len(points) == 2 * n
            data[arm] = ref["score"](points)
            results.append(
                [
                    mode,
                    arm,
                    n,
                    *[points.count(i) for i in (2, 1, 0)],
                    *ref["interval"](data[arm]),
                    *[round(mean(c), 2) for c in reversed(costs)],
                    *[median(c) for c in reversed(counts)],
                ]
            )
        for x, y in [
            ("II", "uct"),
            ("II", "neutral"),
            ("II", "I"),
            ("II", "evaluation"),
            ("II", "policy"),
            ("evaluation", "neutral"),
            ("policy", "neutral"),
        ]:
            contrasts.append(
                [
                    mode,
                    x,
                    y,
                    n,
                    *ref["interval"](
                        [a - b for a, b in zip(data[x], data[y], strict=True)]
                    ),
                ]
            )
        contrasts.append(
            [
                mode,
                "interaction",
                "factorial",
                n,
                *ref["interval"](
                    [
                        a - b - c + d
                        for a, b, c, d in zip(
                            *(
                                data[m]
                                for m in ["II", "policy", "evaluation", "neutral"]
                            ),
                            strict=True,
                        )
                    ]
                ),
            ]
        )
    for name, header, rows in [
        (
            "scores",
            "budget arm pairs W D L pct lo hi zero_us arena_us zero_median arena_median",
            results,
        ),
        ("paired", "budget A B pairs pp lo hi", contrasts),
    ]:
        import io

        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)
        p = rec / f"{name}.csv"
        if saved:
            assert p.read_text() == out.getvalue()
        else:
            p.write_text(out.getvalue())


if __name__ == "__main__":
    if "run" in sys.argv:
        collect("extra" in sys.argv)
    else:
        audit("audit" in sys.argv)
