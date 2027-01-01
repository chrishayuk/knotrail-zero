"""Post-match WDL audit only. This file and its outputs are never loaded by a trainer."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import csv
import io
import math
import runpy
import subprocess
import sys
import time

lab = Path("work/crossover")
published = Path("results/championship2")
root = Path("search-study/iii/records/direct")
scratch = Path("work/iii")
ref = runpy.run_path("scripts/cup-audit.py")
source = published / "games-direct.txt"
games = source.read_text().split()[8:]
starts = (published / "openings.txt").read_text().splitlines()
points = ref["direct"](source, starts)
assert len(games) == 1024 and sum(points) == 728
all_pos = list(dict.fromkeys(g[:i] for g in games for i in range(6, len(g))))


def save(file, data):
    p = root / file
    if p.exists():
        assert data == p.read_text(), file
    else:
        p.write_text(data)


def table(file, header, rows):
    stream = io.StringIO()
    w = csv.writer(stream, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(file, stream.getvalue())


def solve():
    assert (
        sha256((lab / "7x6.book").read_bytes()).hexdigest()
        == "f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53"
    )
    print(len(all_pos), "unique prefixes", flush=True)
    file = scratch / "direct-judge.txt"
    done = file.read_text().splitlines() if file.exists() else []
    assert [x.split()[0] for x in done] == all_pos[: len(done)]
    with (
        subprocess.Popen(
            ["./pons", "-w", "-a"],
            cwd=lab,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as solver,
        file.open("a") as f,
    ):
        for i, line in enumerate(all_pos[len(done) :], len(done)):
            digits = "".join(str(int(x) + 1) for x in line)
            print(digits, file=solver.stdin, flush=True)
            prefix, *scores = solver.stdout.readline().split()
            assert prefix == digits and len(scores) == 7
            verdict = "".join(
                "X" if x == -1000 else "LDW"[1 + (x > 0) - (x < 0)]
                for x in map(int, scores)
            )
            print(line, verdict, file=f, flush=True)
            if i % 1000 == 0:
                print(time.asctime(), i, flush=True)
        solver.stdin.close()
        assert solver.wait() == 0
    save("wdl.txt", file.read_text())


def reproduce():
    body = "".join(s + "\n" for s in all_pos)
    rows = subprocess.check_output(
        ["championship2/target/release/zero-iii", "direct"], input=body, text=True
    ).splitlines()
    zero = [int(x.split()[0]) for x in rows]
    sys.path.insert(0, "neural")
    from external import ArenaNet, direct
    import torch

    torch.set_num_interop_threads(1)
    net = ArenaNet()
    arena = direct(net, all_pos)
    save("policy.txt", "".join(f"{a}{z}\n" for a, z in zip(arena, zero, strict=True)))


def band(i):
    return "opening" if i < 12 else "middle" if i < 26 else "late"


def analyze():
    verdict = dict(line.split() for line in (root / "wdl.txt").read_text().splitlines())
    assert list(verdict) == all_pos
    policy = dict(
        zip(all_pos, (root / "policy.txt").read_text().splitlines(), strict=True)
    )
    actors = ["ARENA", "Zero"]
    agg = defaultdict(Counter)
    own = defaultdict(Counter)
    phase_loss = defaultdict(lambda: [0] * 512)
    per_game = []
    same = defaultdict(lambda: defaultdict(Counter))
    errors = []
    for game, g in enumerate(games):
        trajectory = []
        for i in range(6, len(g)):
            s = g[:i]
            side = (game + i) % 2
            a = int(g[i])
            moves = list(map(int, policy[s]))
            assert moves[side] == a, (game, i, g, moves)
            y = ["XLDW".index(c) - 2 for c in verdict[s]]
            assert all(y[m] >= -1 for m in moves)
            before = max(y)
            after = y[a]
            if trajectory:
                assert trajectory[-1][2] == -before
            trajectory.append((side, before, after))
            change = "LDW"[before + 1] + "LDW"[after + 1]
            consequential = len(set(y) - {-2}) > 1
            gift = i > 6 and trajectory[-2][1] > trajectory[-2][2]
            # A reprieve means the opponent returned a non-losing position.
            reprieve = gift and trajectory[-2][1] == 1
            for phase in ["all", band(i)]:
                k = (actors[side], phase)
                row = agg[k]
                row.update(
                    moves=1,
                    consequential=consequential,
                    errors=after < before,
                    offered=gift,
                    missed=gift and after < before,
                    reprieves=reprieve,
                    relost=reprieve and after == -1,
                )
                row[change] += 1
                own[k][game // 2] += before - after
                phase_loss[phase][game // 2] += (before - after) * (1 if side else -1)
                if consequential:
                    counts = same[k][game // 2]
                    counts.update(
                        n=1, arena=y[moves[0]] == before, zero=y[moves[1]] == before
                    )
            if before > after:
                errors.append(
                    [game, i, actors[side], s, a, change, int(gift), moves[0], moves[1]]
                )
        assert (
            trajectory[-1][2] * (-1 if trajectory[-1][0] == 0 else 1)
            == points[game] - 1
        )
        # First error, first error by each seat and first decline to a loss never returned.
        bad = [i for i, (_, b, a) in enumerate(trajectory) if a < b]
        final = [
            i
            for i in bad
            if trajectory[i][2] == -1
            and all(
                (a if j == trajectory[i][0] else -a) == -1 for j, _, a in trajectory[i:]
            )
        ]

        def at(indices):
            if not indices:
                return ["", ""]
            j = indices[0]
            return [actors[trajectory[j][0]], j + 6]

        first = at(bad)
        irreversible = at(final)
        for name, (who, idx) in [("first_error", first), ("decisive", irreversible)]:
            if who:
                for phase in ["all", band(idx)]:
                    agg[who, phase][name] += 1
        per_game.append(
            [
                game,
                g,
                points[game],
                trajectory[0][1],
                *first,
                *irreversible,
                *[
                    at([j for j in bad if trajectory[j][0] == side])[1]
                    for side in [0, 1]
                ],
            ]
        )
        assert sum(
            (b - a) * (1 if side else -1) for side, b, a in trajectory
        ) == trajectory[0][1] * (1 if game % 2 else -1) - (points[game] - 1)
    assert sum(phase_loss["all"]) == 1024 - sum(points)
    fields = "moves consequential errors WD WL DL offered missed reprieves relost first_error decisive"
    table(
        "breakdown.csv",
        "actor phase " + fields + " cost_points",
        [
            [*k, *[c[f] for f in fields.split()], sum(own[k].values()) / 2]
            for k, c in sorted(agg.items())
        ],
    )
    table("errors.csv", "game ply actor prefix played drop gift arena zero", errors)
    table(
        "games.csv",
        "game moves zero_points_twice start_value_to_play first_error_by ply decisive_by decisive_ply first_ARENA_ply first_Zero_ply",
        per_game,
    )
    compare = []
    for k, count in sorted(same.items()):
        t = sum(count.values(), Counter())
        n = t["n"]
        d = (t["zero"] - t["arena"]) / n
        se = (
            math.sqrt(
                sum((c["zero"] - c["arena"] - d * c["n"]) ** 2 for c in count.values())
                * 512
                / 511
            )
            / n
        )
        compare.append(
            [
                *k,
                n,
                t["arena"],
                t["zero"],
                *[
                    round(100 * z, 4)
                    for z in (
                        t["arena"] / n,
                        t["zero"] / n,
                        d,
                        d - 1.96 * se,
                        d + 1.96 * se,
                    )
                ],
            ]
        )
    table(
        "cross.csv",
        "on_turn phase consequential arena_correct zero_correct arena_pct zero_pct delta lo hi",
        compare,
    )
    table(
        "cost.csv",
        "phase excess_points deficit_pp low high",
        [
            [k, sum(x) / 2, *ref["interval"]([25 * v for v in x])]
            for k, x in sorted(phase_loss.items())
        ],
    )


if __name__ == "__main__":
    root.mkdir(exist_ok=True, parents=True)
    if "run" in sys.argv:
        reproduce()
        solve()
    analyze()
