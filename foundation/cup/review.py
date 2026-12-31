"""Seal fresh scratch records or check the committed receipts without any opponent."""

import csv
from collections import defaultdict
import gzip
import hashlib
from itertools import combinations
import io
import json
from pathlib import Path
from statistics import mean, stdev
import subprocess
import sys
from events import roles, schedule, raw

cup = Path("foundation/cup")
lab = raw.parent
claims = cup / "results"
freeze = sys.argv[1:2] == ["seal"]
if freeze and len(sys.argv) == 3:
    claims = Path(sys.argv[2])
    assert claims.resolve().is_relative_to(lab.resolve())
else:
    assert len(sys.argv) <= 2
assert freeze or not sys.argv[1:]
if freeze:
    claims.mkdir(exist_ok=True)


def keep(path, data):
    if freeze and not path.exists():
        path.write_bytes(data)
    assert path.read_bytes() == data, path


def table(name, rows):
    f = io.StringIO()
    writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    keep(claims / name, f.getvalue().encode())


def get_panel(g):
    path = claims / f"{g}.jsonl.gz"
    if freeze:
        meta = json.loads((raw / f"{g}.json").read_text())
        h = hashlib.sha256()
        for f in (
            "PROTOCOL.md",
            "events.py",
            g + ".py",
            "c4.rs" if g == "c" else "ometer.py",
        ):
            h.update((cup / f).read_bytes())
        assert h.hexdigest() == meta["sha"]
        data = [json.dumps(meta)]
        for a, b, n, us, size in schedule(g):
            loc = raw / f"{g}-{a}-{b}-{n}-{us}"
            assert len(list(loc.iterdir())) == size
            data.extend((loc / str(i)).read_text() for i in range(size))
        if not path.exists():
            path.write_bytes(
                gzip.compress(
                    ("\n".join(data) + "\n").encode(), compresslevel=5, mtime=0
                )
            )
        assert gzip.decompress(path.read_bytes()).decode().splitlines() == data
    with gzip.open(path, "rt") as f:
        rows = iter(map(json.loads, f))
        header = next(rows)
        assert header["events"] == [list(s) for s in schedule(g)]
        roots = header["roots"]
        assert len(roots) == len(set(roots)) == 512
        for a, b, n, us, size in schedule(g):
            yield a, b, n, us, roots[:size], [next(rows) for _ in range(size)]
        assert next(rows, None) is None


def checker(lines):
    return subprocess.check_output(
        [lab / "audit"], text=True, input="".join(s + "\n" for s in lines)
    ).splitlines()


def compare(x, y):
    assert len(x) == len(y)
    data = [[[str(i), v] for i, v in enumerate(r)] for r in (x, y)]
    z = json.loads(
        subprocess.check_output(
            ["target/debug/examples/foundation", "qualify"],
            text=True,
            input=json.dumps(data),
        )
    )
    delta = [25 * (b - a) for a, b in zip(x, y)]
    assert sum(delta) == 25 * z["net"] and z["scored_pairs"] == len(x)
    d = mean(delta)
    radius = 1.96 * stdev(delta) / len(delta) ** 0.5
    return z, (d, d - radius, d + radius)


def fields(d, base=0):
    return dict(zip(("pct", "lo", "hi"), [round(x + base, 5) for x in d], strict=True))


def report():
    assert (
        hashlib.sha256((cup.parent / "results/baseline.json").read_bytes()).hexdigest()
        == "ad309082daa2220a3ed2577083ebedcc19e72e13d88cfda8c3e2dcd082ea8045"
    )
    results = []
    contrasts = []
    controls = defaultdict(dict)
    passes = 0
    for g in "co":
        for a, b, n, us, roots, pairs in get_panel(g):
            signed = []
            sums = []
            lines = []
            cases = [[], []]
            for start, pair in zip(roots, pairs, strict=True):
                assert len(pair) == 2
                for seat, (path, score, telemetry) in enumerate(pair):
                    assert path.startswith(start) and score in (-1, 0, 1)
                    assert len(start) == (6 if g == "c" else 16 + 16 * (len(sums) % 2))
                    lines.append(g + " " + path)
                    signed.append(score)
                    tail = path[len(start) :]
                    acts = bytes.fromhex(tail) if g == "o" else list(map(int, tail))
                    for j, (m, (sims, cost)) in enumerate(
                        zip(acts, telemetry, strict=True)
                    ):
                        if m == 64:
                            passes += 1
                            assert sims == cost == 0
                            continue
                        side = (j + seat) % 2
                        who = (a, b)[side]
                        if us:
                            assert cost >= 0 and sims > 0
                        else:
                            expected = (
                                None
                                if who.startswith("edax")
                                else (
                                    0
                                    if who
                                    in (
                                        "azg",
                                        "direct",
                                        "early",
                                        "persistence",
                                        "old-direct",
                                    )
                                    else n if who in ("uct", "arena") else 100
                                )
                            )
                            assert sims == expected, (who, sims, expected)
                        if who in ("azg", "edax1", "edax3") or (
                            who == "arena" and us == n == 0
                        ):
                            assert cost is None
                        else:
                            assert cost >= 0
                        cases[side].append((sims, cost))
                sums.append(signed[-2] + signed[-1])
            replay = list(map(int, checker(lines)))
            assert replay == [x * (-1) ** (j % 2) for j, x in enumerate(signed)]
            z, d = compare([0] * len(sums), sums)
            row = dict(
                game=g,
                player=a,
                opponent=b,
                opponent_sims=n,
                cpu_target_us=us,
                pairs=len(pairs),
                wins=signed.count(1),
                draws=signed.count(0),
                losses=signed.count(-1),
                **fields(d, 50),
            )
            for label, case in zip(("player", "opponent"), cases):
                row[label + "_turns"] = len(case)
                for measure, x in zip(("sims", "us"), zip(*case)):
                    row[label + "_mean_" + measure] = (
                        round(mean(x), 4) if None not in x else ""
                    )
            results.append(row)
            controls[g, b, n, us][a] = sums
    for (g, b, n, us), group in controls.items():
        for x, y in combinations(group, 2):
            z, d = compare(group[x], group[y])
            contrasts.append(
                dict(
                    game=g,
                    opponent=b,
                    opponent_sims=n,
                    cpu_target_us=us,
                    plus=y,
                    minus=x,
                    **fields(d),
                    **z,
                )
            )
    table("events.csv", results)
    table("paired.csv", contrasts)
    print(
        "Verified",
        len(results),
        "events",
        2 * sum(r["pairs"] for r in results),
        "games",
        passes,
        "passes",
        len(contrasts),
        "paired contrasts",
    )


def exams():
    if freeze:
        for name in ("endgames.jsonl", "pons.json", "recheck.json"):
            keep(claims / name, (lab / name).read_bytes())
        keep(
            claims / "parity.json",
            (lab / "check/search-study/iii/records/native/check.json").read_bytes(),
        )
    parity = json.loads((claims / "recheck.json").read_text())
    assert parity["same_as_pilot"] == parity["network_moves"] > 0
    assert set(parity["fixed_decisions"]) == {
        f"{g}-{a}-{b}-{n}-{us}"
        for g in "co"
        for a, b, n, us, size in schedule(g)
        if us == 0
    }
    assert min(parity["fixed_decisions"].values()) > 0
    arena = json.loads((claims / "parity.json").read_text())
    assert arena["same_direct"] == arena["positions"] == 6705
    for key in ("16", "100"):
        assert arena[key]["n"] == arena[key]["same"] == 96
    pons = json.loads((claims / "pons.json").read_text())
    measures = []
    with open("results/championship2/solver.csv") as f:
        counts = [int(r["right"]) for r in csv.DictReader(f)]
    fixed = Path("results/championship2")
    actions = [s.split()[1] for s in (fixed / "positions.txt").read_text().splitlines()]
    actions.append((fixed / "arena-actions.txt").read_text().strip())
    assert list(pons) == [*roles, *["old-" + r for r in roles], "arena"]
    for i, (role, r) in enumerate(pons.items()):
        assert r["cases"] == 6705
        assert r["same_decisions"] == 6705
        assert r["actions_sha256"] == hashlib.sha256(actions[i].encode()).hexdigest()
        if i < 6:
            assert counts[i] == r["right"]
        measures.append(dict(game="c", player=role, correct=r["right"], tested=6705))
    tests = [
        json.loads(r) for r in (claims / "endgames.jsonl").read_text().splitlines()
    ]
    assert len(tests) == len({r[0] for r in tests}) == 1024
    values = checker("solve " + r[0] for r in tests)
    right = [0] * 3
    for (_, actions, record), line in zip(tests, values, strict=True):
        it = iter(line.split())
        assert record == {k: int(v) for k, v in zip(it, it, strict=True)}
        assert len(actions) == 3
        for i, m in enumerate(actions):
            right[i] += record[str(m)] == max(record.values())
    for role, n in zip(roles, right, strict=True):
        measures.append(dict(game="o", player=role, correct=n, tested=len(tests)))
    table("accuracy.csv", measures)
    print("Accuracy", right)


if __name__ == "__main__":
    report()
    exams()
