"""Audit the frozen examination, including all match and defence transcripts."""

import csv
import json
import runpy
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from structure_diagnose import lines, models, key, seen
from structure_pairs import root

ref = runpy.run_path("scripts/cup-audit.py")
names = [p.stem for p in models()]


def save(name, header, rows):
    with (root / f"{name}.csv").open("w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def matches():
    starts = lines("championship.txt")
    assert len(starts) == 512
    scores = {}
    arena = {}
    for m in names:
        a, n, b, k, w, d, lost, p, *games = lines(f"games-{m}.txt")[0].split()
        assert (a, n, b, k) == ("ARENA", "0", m, "0")
        assert len(games) == len(p) == 1024
        assert [int(w), int(d), int(lost)] == [p.count(i) for i in "210"]
        for i, s in enumerate(games):
            for t in range(6 + i % 2, len(s), 2):
                assert arena.setdefault(s[:t], s[t]) == s[t]
        scores[m] = [
            ref["check_game"](i, s, int(p[i]), starts) for i, s in enumerate(games)
        ]
    print("Distinct external decisions", len(arena))
    rows = []
    for m, v in scores.items():
        control = "direct" if m == "direct" else "ordinary-" + m.split("-")[1]
        pairs = ref["score"](v)
        delta = [
            a - b for a, b in zip(pairs, ref["score"](scores[control]), strict=True)
        ]
        rows.append(
            [
                m,
                *[v.count(i) for i in (2, 1, 0)],
                *ref["interval"](pairs),
                *ref["interval"](delta),
            ]
        )
    save(
        "matches",
        "model wins draws losses score lo hi vs_ordinary lo_delta hi_delta",
        rows,
    )


def changes(base, v):
    return [len(v), len(base & v), len(v - base), len(base - v)]


def strategies(used):
    old = {
        s: f
        for s, f, *_ in (
            r.split()
            for r in Path("results/zero-iii/guarantees.txt").read_text().splitlines()
        )
    }
    panels = {"original": set(), "fresh": set()}
    wins = defaultdict(set)
    checked = set()
    unique = set()
    for r in lines("proofs.txt"):
        group, s, *results = r.split()
        assert len(results) == 3 * len(names)
        assert key(s) not in unique
        unique.add(key(s))
        if group == "original":
            assert old[s] == results[0]
        panels[group].add(s)
        for m, flag, n, trace in zip(
            names, results[::3], results[1::3], results[2::3], strict=True
        ):
            assert int(n) > 0
            if flag == "W":
                assert trace == "-"
                wins[m].add(s)
            else:
                assert flag == "F"
                if (s, trace) not in checked:
                    whole = s + "".join(str(int(c) - 1) for c in trace)
                    assert ref["winner"](whole) != len(s) % 2
                    checked.add((s, trace))
    assert panels["original"] == set(old)
    panels["fresh_filtered"] = {s for s in panels["fresh"] if key(s) not in used}
    rows = []
    for group, states in panels.items():
        for m in names:
            v = wins[m] & states
            source = wins[m.replace("compact", "recursive")] & states
            rows.append(
                [
                    group,
                    m,
                    len(states),
                    *changes(wins["direct"] & states, v),
                    len(v - source),
                    len(source - v),
                ]
            )
    save(
        "strategies",
        "panel model roots guarantees retained acquired lost pruning_gain pruning_loss",
        rows,
    )


def expression(answers):
    labels = dict(row.split() for row in lines("conflict-labels.txt"))
    roots = [s for row in lines("theory.txt") for s in row.split()[1:3]]
    assert len(roots) == len(set(roots)) == 618
    assert len({key(s) for s in roots}) == 599
    consequential = {s for s in roots if len(set(labels[s]) - {"X"}) > 1}
    assert len(consequential) == 274
    rows = []
    for row in csv.DictReader(lines("bounds.csv")):
        m = row["model"]
        v = dict(zip(labels, answers[m][-len(labels) :], strict=True))
        assert all(labels[s][v[s]] != "X" for s in roots)
        best = {s: next(c for c in "WDL" if c in labels[s]) for s in roots}
        actual = sum(labels[s][v[s]] == best[s] for s in roots)
        assert actual <= int(row["achieved"]) == int(row["upper"])
        rows.append(
            [m, actual, actual - 344, row["achieved"], int(row["achieved"]) - 344]
        )
    save(
        "expression",
        "model actual_all actual_consequential maximum_all maximum_consequential",
        rows,
    )


def decisions(used):
    data = Path("work/crossover/pons.json").read_bytes()
    assert (
        sha256(data).hexdigest()
        == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    p = json.loads(data)["positions"]
    assert len(p) == 6705
    labels = dict(r.split() for r in lines("family-labels.txt"))
    cases = [
        tuple(0 if v < 0 else 1 if v == 0 else 2 for v in row["scores"]) for row in p
    ]
    answers = {m: list(map(int, x)) for m, x in (r.split() for r in lines("panel.txt"))}
    assert list(answers) == names
    good = {}
    fam = {}
    rows = []
    for m, a in answers.items():
        assert len(a) == len(cases) + len(labels) + len(lines("conflict-labels.txt"))
        assert all(r["scores"][c] != -1000 for r, c in zip(p, a))
        good[m] = {i for i, (v, c) in enumerate(zip(cases, a)) if v[c] == max(v)}
        fam[m] = dict(zip(labels, a[len(p) : len(p) + len(labels)], strict=True))
        assert all(labels[s][c] != "X" for s, c in fam[m].items())
    assert len(good["direct"]) == 4924
    for m, a in answers.items():
        other = answers[m.replace("compact", "recursive")]
        rows.append(
            [
                m,
                *changes(good["direct"], good[m]),
                sum(x != y for x, y in zip(a[: len(p)], other)),
            ]
        )
    save("accuracy", "model correct retained acquired lost changed_by_pruning", rows)

    expression(answers)
    starts = lines("families.txt")
    games = defaultdict(list)
    for r in lines("paths.txt"):
        group, i, s, y, a = r.split()
        games[group, int(i)].append((s, int(y), int(a)))
    assert len(games) == 768
    rows = []
    for group in ["random", "rollout", "guided"]:
        sample = {}
        for i, start in enumerate(starts):
            path = games[group, i]
            end = path[-1][0] + str(path[-1][2])
            assert path[0][0] == start
            winner = ref["winner"](end)
            value = 1 if winner is None else 2
            for j, (s, y, a) in reversed(list(enumerate(path))):
                assert s + str(a) == end[: 7 + j] and labels[s][y] != "X"
                assert labels[s][a] == "LDW"[value]
                value = 2 - max("LDW".index(c) for c in labels[s] if c != "X")
            for s, y, a in path[1:]:
                if key(s) not in used:
                    sample.setdefault(key(s), (s, y))
        valid = {
            s: next(c for c in "WDL" if c in labels[s])
            for s, _ in sample.values()
            if len(set(labels[s]) - {"X"}) > 1
        }
        for m, v in fam.items():
            agree = sum(v[s] == y for s, y in sample.values())
            right = sum(labels[s][v[s]] == best for s, best in valid.items())
            rows.append([group, m, len(sample), agree, len(valid), right])
    save("families", "family model boards agree consequential optimal", rows)


def capacity():
    groups = defaultdict(list)
    for path in sorted(root.glob("capacity-*.txt")):
        for line in path.read_text().splitlines():
            seed, arm, width, block, bits = line.split()
            assert len(bits) == 5 and bits == "".join(sorted(bits, reverse=True))
            groups[arm, width].append(list(map(int, bits)))
    assert all(len(g) == 6 for g in groups.values())
    save(
        "capacity",
        "model slots n512 n640 n768 n896 n1024",
        [[*k, *map(sum, zip(*g))] for k, g in groups.items()],
    )


if __name__ == "__main__":
    matches()
    capacity()
    used = set().union(*(seen(i) for i in range(301001, 301004)))
    strategies(used)
    decisions(used)
