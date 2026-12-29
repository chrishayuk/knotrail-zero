"""Post-freeze assessment. Run with PYTHONPATH=scripts:neural."""

import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
from statistics import mean, stdev
import subprocess
import sys

from discover import lab, root, binary, run, save, write
from represent2_integrity import terminal


def frozen():
    for row in (root / "players.sha256").read_text().splitlines():
        digest, p = row.split()
        assert sha256(Path(p).read_bytes()).hexdigest() == digest
    for r in csv.DictReader((root / "episodes.csv").read_text().splitlines()):
        assert (
            sha256((lab / (r["seed"] + ".train")).read_bytes()).hexdigest()
            == r["evidence_sha256"]
        )
    cfg = json.loads((root / "models.json").read_text())
    return {n: cfg["prior"] + [s] for n, s in cfg["players"].items()}


def ci(values):
    m = mean(values)
    err = 1.96 * stdev(values) / math.sqrt(len(values))
    return [round(x, 5) for x in (m, m - err, m + err)]


def matches():
    from crossover import challenge
    from structure_exam import FixedArena
    from represent_exam import Policy

    start = (root / "starts.txt").read_text().splitlines()
    assert len(start) == 256
    arena = FixedArena()
    records = []
    points = {}
    result = []
    for name, spec in frozen().items():
        player = Policy.__new__(Policy)
        player.name = name
        player.n = player.micros = 0
        player.proc = subprocess.Popen(
            [binary / "discover_chain", "play", *spec],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        buf = io.StringIO()
        challenge(arena, player, start, buf)
        text = buf.getvalue()
        records.append(text)
        a, _, b, _, lost, draw, won, vector, *games = text.split()
        assert a == "ARENA" and b == name and len(games) == len(vector) == 512
        turns = []
        for i, s in enumerate(games):
            assert s.startswith(start[i // 2])
            w = terminal(s)
            assert int(vector[i]) == (1 if w is None else 2 * int(w == i % 2))
            turns.extend((s[:j], s[j]) for j in range(9 - i % 2, len(s), 2))
        assert run("discover_chain", ["play", *spec], (p for p, m in turns)) == [
            m for p, m in turns
        ]
        pts = [
            25 * (4 - int(a) - int(b))
            for a, b in zip(vector[::2], vector[1::2], strict=True)
        ]
        points[name] = pts
        result.append([name, won, draw, lost, *ci(pts)])
    for row in result:
        row.extend(
            ci([a - b for a, b in zip(points[row[0]], points["filter"], strict=True)])
        )
    arena.close()
    write(
        "matches", "name won drawn lost pct lo hi vs_filter delta_lo delta_hi", result
    )
    write(
        "pairs",
        "opening " + " ".join(points),
        zip(start, *points.values(), strict=True),
    )
    save(root / "games.txt", "".join(records))


def holdout():
    return [r.split()[1:] for r in (lab / "308005.train").read_text().splitlines()]


def proofs():
    from player import position, play, result, legal

    def instant(p):
        b = position(p)
        return any(result(play(b, m)) == -1 for m in legal(b))

    roots = [
        r.split()[1]
        for r in Path("results/represent2/verification.txt").read_text().splitlines()
        if r.startswith("primary ")
    ]
    assert len(roots) == 855
    extra = [s for s, m in holdout() if len(s) >= 26 and not instant(s)]
    ledger = []
    for source, boards in [("old", roots), ("new", extra)]:
        successes = {}
        records = []
        for name, spec in frozen().items():
            lines = run("discover_chain", ["verify", *spec], boards)
            wins = set()
            witnesses = []
            for expected, line in zip(boards, lines, strict=True):
                pos, flag, n, path = line.split()
                assert pos == expected and flag in ("W", "F")
                records.append(f"{name} {line}\n")
                if flag == "W":
                    wins.add(pos)
                else:
                    s = pos + "".join(str(int(x) - 1) for x in path)
                    assert terminal(s) != len(pos) % 2
                    witnesses.extend((s[:j], s[j]) for j in range(len(pos), len(s), 2))
            assert run(
                "discover_chain", ["play", *spec], (p for p, _ in witnesses)
            ) == [c for _, c in witnesses]
            successes[name] = wins
            print(source, name, len(boards), len(wins), flush=True)
        save(root / (source + "-proofs.txt"), "".join(records))
        for name, won in successes.items():
            previous = successes["plain" if name in ("plain", "filter") else "filter"]
            ledger.append(
                [
                    source,
                    name,
                    len(boards),
                    len(won),
                    len(previous & won),
                    len(previous - won),
                    len(won - previous),
                ]
            )
    write("guarantees", "panel name roots wins retained lost acquired", ledger)


def panels():
    from crossover import cases

    sets = {
        "holdout": holdout(),
        "old": [
            r.split()
            for r in Path("work/represent2/outcomes.txt").read_text().splitlines()
        ],
        "public": [
            (
                r["moves"],
                "".join(
                    "X" if x == -1000 else "LDW"[1 + int(x > 0) - int(x < 0)]
                    for x in r["scores"]
                ),
            )
            for r in cases()
        ],
    }
    scores = []
    changes = []
    for pop, rows in sets.items():
        choices = {}
        for name, spec in frozen().items():
            moves = run("discover_chain", ["play", *spec], (s for s, m in rows))
            choices[name] = moves
            changes.append(f"{pop} {name} {''.join(moves)}\n")
        for name, moves in choices.items():
            for phase, low, high in [
                ("all", 0, 42),
                ("early", 0, 12),
                ("middle", 12, 26),
                ("late", 26, 42),
            ]:
                eligible = correct = gains = losses = changed = total = 0
                for (s, m), c, d in zip(rows, moves, choices["filter"], strict=True):
                    if not low <= len(s) < high:
                        continue
                    total += 1
                    changed += int(c != d)
                    assert m[int(c)] != "X"
                    if len(set(m) - {"X"}) < 2:
                        continue
                    best = max(m, key="X01LDW".index)
                    new = m[int(c)] == best
                    old = m[int(d)] == best
                    eligible += 1
                    correct += int(new)
                    gains += int(new and not old)
                    losses += int(old and not new)
                scores.append(
                    [
                        pop,
                        name,
                        phase,
                        total,
                        eligible,
                        correct,
                        round(100 * correct / eligible, 5),
                        changed,
                        gains,
                        losses,
                    ]
                )
    save(root / "choices.txt", "".join(changes))
    write(
        "panels",
        "panel name phase boards consequential optimal pct changed gained lost",
        scores,
    )


if __name__ == "__main__":
    for task in sys.argv[1:]:
        {"matches": matches, "proofs": proofs, "panels": panels}[task]()
