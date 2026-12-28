"""Audit the paired results and generate the offline Arena leaderboard (stdlib only)."""

import argparse
import json
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("root", type=Path, nargs="?", default=Path("results/tournament"))
parser.add_argument(
    "--write", type=Path, help="save JSON instead of checking the shipped copy"
)
args = parser.parse_args()
if not __debug__:
    raise ValueError("run without -O")


def rows(name):
    return [
        r.split() for r in (args.root / (name + ".txt")).read_text().splitlines()[1:]
    ]


def label(key):
    group, *ids = key.split("-")
    seed = ids[0] if ids else None
    if group == "arena":
        return "Arena value", f"Seed {seed} · Generation {ids[1]}"
    if group == "guided":
        return "Arena policy + value", f"Seed {seed} · Final policy"
    if group == "early":
        return "Early policy", f"Seed {seed} · Generation {7 if seed == '1' else 5}"
    if group in ("confirmed", "pooled"):
        name = "Replay repair" if group == "confirmed" else "Reflected repair"
        return name, f"Seed {seed} · Generation 15 refit"
    if group in ("shared", "frame"):
        name = "Shared scores" if group == "shared" else "Fixed orientation"
        return name, f"History {seed} · Five specialists"
    if key == "ema-direct":
        return "Consolidated policy", "Seed 101 · G100 · Window 6"
    if group == "ema":
        return "Consolidated", f"Seed {ids[1]} · G100 · Window {seed}"
    if key == "mirror-ema":
        return "Reflected consolidation", "Seed 101 · G100 · Window 6"
    return {
        "joint": "Repair + value",
        "joint-mirror": "Reflected combination",
        "joint-prove": "Reflected + proofs",
        "joint-fast": "Reflected single leaf",
    }[key], "G15 repair (3) + G100 value (101)"


def board(line):
    columns = [""] * 7
    for turn, mv in enumerate(line):
        assert mv in "1234567"
        columns[int(mv) - 1] += "AB"[turn % 2]
    assert max(map(len, columns)) <= 6
    return columns


seen = set()
roots = rows("openings")
assert Counter(r for r, _ in roots) == dict(screen=96, ladder=192, league=64)
for _, line in roots:
    b = board(line)
    assert len(line) == 4 and b != b[::-1]
    seen.add(tuple(min(b, b[::-1])))
assert len(seen) == 352
cases = rows("endgames")
assert Counter(v for _, v, _ in cases) == {"1": 64, "0": 64, "-1": 64}
masks = []
for line, z, mask in cases:
    b = board(line)
    seen.add(tuple(min(b, b[::-1])))
    legal = sum(1 << i for i, col in enumerate(b) if len(col) < 6)
    assert len(line) == 28 and 0 < int(mask) == int(mask) & legal
    masks.append((int(z), int(mask), legal))
assert len(seen) == 544
accuracy = {}
for key, total, right, tested, wins, draws, moves in rows("accuracy"):
    assert len(moves) == len(cases)
    check = []
    for mv, (z, mask, legal) in zip(moves, masks):
        bit = 1 << (int(mv) - 1)
        assert bit & legal
        check.append((int(bool(bit & mask)), mask != legal, z))
    assert list(map(int, [total, right, tested, wins, draws])) == [
        sum(x for x, _, _ in check),
        sum(x for x, t, _ in check if t),
        sum(t for _, t, _ in check),
        sum(x for x, _, z in check if z == 1),
        sum(x for x, _, z in check if z == 0),
    ]
    accuracy[key] = dict(right=int(right), tested=int(tested))

tracks = {}
totals = defaultdict(Counter)
samples = defaultdict(list)
fixtures = set()
count = 0


def record(key, event, w, d, lost, calls, other, us, theirs, scores):
    totals[key, event].update(
        wins=w, draws=d, losses=lost, calls=calls, other=other, us=us, theirs=theirs
    )
    samples[key, event].append(scores)


for file in ["screen", "ladder", "perfect", "rivals", "league", "confirm", "remaining"]:
    for key, track, opp, w, d, lost, calls, other, us, theirs, digits in rows(file):
        stage = "confirm" if file == "remaining" else file
        if stage == "screen":
            assert key not in tracks and opp == "100" and track in ("Direct", "Guided")
            tracks[key] = track
        assert track == tracks[key] and (stage, key, opp) not in fixtures
        fixtures.add((stage, key, opp))
        w, d, lost, calls, other = map(int, [w, d, lost, calls, other])
        us, theirs = float(us), float(theirs)
        assert min(calls, other, us, theirs) > 0
        assert len(digits) == dict(screen=96, league=64, confirm=2401).get(stage, 192)
        pairs = [divmod(int(i), 3) for i in digits]
        assert Counter(v for pair in pairs for v in pair) == Counter(
            {2: w, 1: d, 0: lost}
        )
        if stage == "perfect":
            assert all(
                a <= 1 + z and b <= 1 - z for (a, b), (z, _, _) in zip(pairs, masks)
            )
        count += w + d + lost
        scores = [25 * (a + b) for a, b in pairs]
        event = opp if stage in ("ladder", "rivals") else stage
        record(key, event, w, d, lost, calls, other, us, theirs, scores)
        if stage == "league":
            record(
                opp,
                event,
                lost,
                d,
                w,
                other,
                calls,
                theirs,
                us,
                [100 - v for v in scores],
            )

finals = set(accuracy)
assert len(tracks) == 66 and len(finals) == 15 and finals <= tracks.keys()
assert sum(s == "league" for s, _, _ in fixtures) == 105
for a, b in combinations(finals, 2):
    assert ("league", a, b) in fixtures or ("league", b, a) in fixtures
for key, track in tracks.items():
    expected = {"screen"}
    if key in finals:
        expected.update("0 30 100 300 1000 3000 10000 ab6 clock perfect league".split())
        if track == "Direct":
            expected.add("calibrated")
        expected.add("confirm")
        assert {opp for s, k, opp in fixtures if s == "confirm" and k == key} == {
            "244007",
            "244008",
            "244009",
        }
    assert {s for k, s in totals if k == key} == expected
assert count == 302106

# Cluster colours, opponents and repeated streams by opening before estimating spread.
points = {}
output = []
for (key, event), raw in sorted(samples.items()):
    assert len(raw) == {"confirm": 3, "league": 14}.get(event, 1)
    xs = points[key, event] = list(map(mean, zip(*raw)))
    c = totals[key, event]
    score = mean(xs)
    assert (
        abs(
            score
            - 50 * (2 * c["wins"] + c["draws"]) / (c["wins"] + c["losses"] + c["draws"])
        )
        < 1e-8
    )
    margin = 1.96 * stdev(xs) / sqrt(len(xs))
    name, source = label(key)
    output.append(
        dict(
            id=key,
            name=name,
            source=source,
            event=event,
            track=tracks[key],
            wins=c["wins"],
            draws=c["draws"],
            losses=c["losses"],
            lower=round(max(0, score - margin), 4),
            upper=round(min(100, score + margin), 4),
            cpu=round(c["us"] / c["calls"], 4),
            otherCPU=round(c["theirs"] / c["other"], 4),
            **(accuracy[key] if event == "perfect" else {}),
        )
    )

print(f"Verified {count:,} games, {len(output)} standings")
for event in "league 100 clock ab6 perfect confirm".split():
    for track in ["Direct", "Guided"]:
        best = sorted(
            [
                (mean(xs), k)
                for (k, s), xs in points.items()
                if s == event and tracks[k] == track
            ],
            reverse=True,
        )
        print(event, track, *[f"{k} {v:.2f}" for v, k in best[:3]])
for a, b in [
    ("pooled-3", "confirmed-3"),
    ("joint-mirror", "ema-6-101"),
    ("joint-prove", "joint-mirror"),
]:
    delta = [x - y for x, y in zip(points[a, "confirm"], points[b, "confirm"])]
    print(
        f"{a} vs {b}, all sequences: {mean(delta):+.2f} ± {1.96 * stdev(delta) / sqrt(len(delta)):.2f} pp"
    )
data = json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
if args.write:
    args.write.write_text(data)
else:
    assert Path("arena/Players/tournament.json").read_text() == data
