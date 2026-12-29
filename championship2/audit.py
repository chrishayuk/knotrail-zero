"""Verify transcripts independently of the players and derive Arena's two tables."""

from collections import defaultdict
import csv
import importlib.util
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

root = Path("results/championship2")
spec = importlib.util.spec_from_file_location("cup_audit", "scripts/cup-audit.py")
cup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cup)
cup.ROOT = root
starts = (root / "openings.txt").read_text().splitlines()
new = ["iii-direct", "iii-guided", "iii-champion"]
old = ["pooled-3", "joint-mirror", "mirror-ema"]
six = new + old
steps = ["0", "30", "100", "300", "1000", "3000", "10000"]
archive = json.loads(Path("arena/Players/tournament.json").read_text())
names = {
    r["id"]: (r["name"], r["source"], r["track"])
    for r in archive
    if r["event"] == "league"
}
assert len(names) == 15
for p, source in zip(new, ["Autonomous DISCOVER", "50% root blend", "25% root blend"]):
    names[p] = (
        "Zero III " + p[4:].title(),
        source,
        "Direct" if p == new[0] else "Guided",
    )


def solver():
    data = Path("work/crossover/pons.json").read_bytes()
    assert (
        sha256(data).hexdigest()
        == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    positions = json.loads(data)["positions"]
    assert len(positions) == 6705
    models = [
        line.split() for line in (root / "positions.txt").read_text().splitlines()
    ]
    assert [a for a, _ in models] == six
    results = []
    for name, actions in models:
        count = 0
        for p, a in zip(positions, map(int, actions), strict=True):
            scores = p["scores"]
            assert scores[a] != -1000 and max(scores) >= 0
            count += scores[a] > 0 if max(scores) > 0 else scores[a] == 0
        results.append(
            [name, count, len(positions), round(100 * count / len(positions), 5)]
        )
    cup.save(root / "solver.csv", "id right tested pct", results)
    print(results)


def fixed():
    schedule = {("league", frozenset(pair)): 64 for pair in combinations(names, 2)}
    schedule.update({("duel", pair): 512 for pair in zip(new, old)})
    schedule.update({("ladder", (a, b)): 192 for a in six for b in steps})
    records = defaultdict(list)
    paths = ["league", "duels"] + ["ladder-" + p for p in six]
    games = 0
    for path in paths:
        for line in (root / (path + ".txt")).read_text().splitlines():
            event, a, b, num, s, pts, ca, cb, ta, tb = line.split()
            assert (
                path
                == {"league": "league", "duel": "duels", "ladder": "ladder-" + a}[event]
            )
            i = int(num)
            assert s[:6] == starts[i // 2]
            cup.check_game(i, s, int(pts), starts)
            assert (
                int(ca) == (len(s) - 6 + 1 - i % 2) // 2
                and int(cb) == (len(s) - 6 + i % 2) // 2
            )
            assert 0 <= float(ta) < 1e10 and 0 <= float(tb) < 1e10
            match = records[event, a, b]
            assert i == len(match)
            match.append((int(pts), int(ca), int(cb), float(ta), float(tb)))
            games += 1
    rows = []
    table = defaultdict(list)
    for (ev, a, b), entries in records.items():
        key = frozenset((a, b)) if ev == "league" else (a, b)
        assert len(entries) == 2 * schedule.pop((ev, key))
        results = cup.summarize(a, [x[0] for x in entries])
        rows.append([ev, a, b, *results[1:8]])
        tile = b if ev == "ladder" else ev
        table[tile, a].append(entries)
        if ev == "league":
            table[tile, b].append([(2 - z, d, c, v, u) for z, c, d, u, v in entries])
    assert not schedule and games == 38784
    cup.save(
        root / "matches.csv",
        "event player opponent games wins draws losses pct low high",
        rows,
    )
    changes = []
    for current, original in zip(new, old):
        for opponent in steps:

            def paired(name):
                return cup.score([row[0] for row in records["ladder", name, opponent]])

            a, b = paired(original), paired(current)
            delta = [y - x for x, y in zip(a, b, strict=True)]
            changes.append(
                [
                    current,
                    original,
                    opponent,
                    *cup.interval(a)[:1],
                    *cup.interval(b)[:1],
                    *cup.interval(delta),
                ]
            )
    cup.save(
        root / "ladder-changes.csv",
        "player reference simulations I_pct III_pct difference_pp low high",
        changes,
    )
    cards = []
    for (event, player), group in table.items():
        assert len(group) == (17 if event == "league" else 1)
        points, ca, cb, ta, tb = zip(*(row for g in group for row in g))
        # Group every opponent on the same opening before estimating uncertainty.
        pairs = [
            sum(xs) / len(xs)
            for xs in zip(*(cup.score([r[0] for r in g]) for g in group))
        ]
        _, lo, hi = cup.interval(pairs)
        name, source, track = names[player]
        cards.append(
            dict(
                id=player,
                name=name,
                source=source,
                track=track,
                event=event,
                wins=points.count(2),
                draws=points.count(1),
                losses=points.count(0),
                lower=lo,
                upper=hi,
                cpu=round(sum(ta) / sum(ca), 4),
                otherCPU=round(sum(tb) / sum(cb), 4),
            )
        )
    league = sorted(
        (r for r in cards if r["event"] == "league"),
        key=lambda r: -(2 * r["wins"] + r["draws"]),
    )
    cup.save(
        root / "standings.csv",
        "id wins draws losses pct low high",
        [
            [
                r["id"],
                r["wins"],
                r["draws"],
                r["losses"],
                round(50 * (2 * r["wins"] + r["draws"]) / (128 * 17), 5),
                r["lower"],
                r["upper"],
            ]
            for r in league
        ],
    )
    print("Verified", games, "fixed-budget games")
    return cards


def export():
    cards = fixed()
    timing = {r["ms"]: r for r in csv.DictReader((root / "timing.csv").open())}
    for row in csv.DictReader((root / "scores.csv").open()):
        b = row["budget"]
        player = new[0 if b == "direct" else 1]
        name, source, track = names[player]
        cards.append(
            dict(
                id=player,
                name=name,
                source=source,
                track=track,
                event="arena-" + b,
                wins=int(row["wins"]),
                draws=int(row["draws"]),
                losses=int(row["losses"]),
                lower=float(row["low"]),
                upper=float(row["high"]),
                cpu=1000 * float(timing[b]["guided_ms"]) if b in timing else None,
                otherCPU=1000 * float(timing[b]["arena_ms"]) if b in timing else None,
            )
        )
    accuracy = {r["id"]: r for r in csv.DictReader((root / "solver.csv").open())}
    for card in cards:
        if card["id"] in accuracy:
            s = accuracy[card["id"]]
            card.update(right=int(s["right"]), tested=int(s["tested"]))
    Path("arena/Players/championship2.json").write_text(
        json.dumps(cards, indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] == ["progress"]:
        cup.audit(Path("work/ii/timed"), partial=True)
    elif sys.argv[1:] == ["fixed"]:
        solver()
        fixed()
    else:
        assert len(sys.argv) == 1
        cup.audit(root)
        if Path("work/crossover/pons.json").exists():
            solver()
        export()
