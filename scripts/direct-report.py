"""Replay the external assessments and compute paired intervals and retention."""

import csv
from pathlib import Path
from statistics import mean
from hashlib import sha256
import json
import runpy
from collections import defaultdict
from itertools import groupby

root = Path("results/zero-iii")
lab = Path("work/zero-iii")
ref = runpy.run_path("scripts/cup-audit.py")
winner = ref["winner"]
levels = dict(zip("XLDW", range(-1, 3)))


def rows(p):
    return [x.split() for x in p.read_text().splitlines()]


def key(s):
    b = [""] * 7
    for j, c in enumerate(s):
        b[int(c)] += str(j % 2)
    return tuple(min(b, b[::-1]))


def save(name, fields, data):
    with (root / name).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields.split())
        w.writerows(data)


def exposure():
    used = set()
    roots = set()
    dev = defaultdict(list)
    for seed in range(301001, 301004):
        logs = rows(lab / f"path-{seed}.txt")
        games = 0
        for g, group in groupby(logs, lambda r: int(r[0])):
            game = list(group)
            assert games == g
            games += 1
            full = game[-1][1] + game[-1][-2]
            w = winner(full)
            for i, r in enumerate(game, 6):
                assert r[1] == full[:i] and r[-2] == full[i]
                assert int(r[-1]) == (0 if w is None else (1 if w == i % 2 else -1))
                if g >= 1024:
                    dev[seed].append(key(r[1]))
                if g < 1024:
                    roots.add(key(r[1]))
                    used.add(key(r[1]))
                    n = 7 - sum(full[:i].count(str(c)) == 6 for c in range(7))
                    for branch in r[4 + 2 * n : -2 : 2]:
                        for j in range(1, len(branch) + 1):
                            used.add(key(r[1] + branch[:j]))
        assert games == 1152
    sensitivities = []
    for seed, states in dev.items():
        distinct = list(dict.fromkeys(k for k in states if k not in roots))
        print(
            seed,
            "held out",
            len(distinct),
            "overlap with branch traces",
            sum(k in used for k in distinct),
        )
        ranks = []
        for i, arm, terms, hits, size, target, selected in rows(root / "dev.txt"):
            if int(i) != seed:
                continue
            assert len(distinct) == int(size)
            count = sum(
                x == y
                for x, y, k in zip(target, selected, distinct, strict=True)
                if k not in used
            )
            sensitivities.append(
                [seed, arm, count, sum(k not in used for k in distinct)]
            )
            if arm != "parent":
                ranks.append((-count, int(terms), arm))
        print("Trace-screened ranking", sorted(ranks)[:3])
    save("sensitivity.csv", "seed arm matches roots", sensitivities)
    return used


def measure(bits, parent):
    return [
        sum(bits),
        sum(a and not b for a, b in zip(bits, parent)),
        sum(b and not a for a, b in zip(bits, parent)),
    ]


def panels():
    public = Path("work/crossover/pons.json")
    assert (
        sha256(public.read_bytes()).hexdigest()
        == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    published = json.loads(public.read_text())["positions"]
    labels = [
        [(-1 if v == -1000 else 1 + (v > 0) - (v < 0)) for v in r["scores"]]
        for r in published
    ]
    old = rows(root / "referee.txt")
    labels.extend([[levels[c] for c in v] for s, v in old])
    useful = [i + 6705 for i, (_, v) in enumerate(old) if len(set(v) - {"X"}) > 1]
    assert len(useful) == 9111
    boards = [r["moves"] for r in published] + [s for s, v in old]
    used = exposure()
    hold = [i for i in range(6705) if key(boards[i]) not in used]
    print("Unexposed public", len(hold))
    report = []
    dev = {}
    by_arm = defaultdict(list)
    for seed, arm, terms, hits, size, teacher, chosen in rows(root / "dev.txt"):
        assert len(teacher) == int(size) == len(chosen)
        assert int(hits) == sum(a == b for a, b in zip(teacher, chosen))
        dev[f"{arm}-{seed}"] = int(terms), int(hits), int(size)
    for name, seq in rows(root / "panel.txt"):
        selected = [r[int(m)] for r, m in zip(labels, seq, strict=True)]
        assert min(selected) >= 0
        ok = [m == max(r) for r, m in zip(labels, selected)]
        if name == "direct":
            parent = ok
            assert sum(ok[:6705]) == 4924
            assert seq[6705:] == "".join(r[1] for r in rows(root / "choices.txt"))
            assert sum(ok[i] for i in useful) == 6809
        data = [name, *dev.get(name, (480, "", ""))]
        for group in [range(6705), useful, hold]:
            data.extend(measure([ok[i] for i in group], [parent[i] for i in group]))
        report.append(data)
        arm = name.rsplit("-", 1)[0]
        by_arm[arm].append(data)
    assert len(report) == 43
    save(
        "panels.csv",
        "name terms dev_hits dev_n public_hits gained lost match_hits gained_match lost_match screened_hits gained_screened lost_screened",
        report,
    )
    for arm, group in by_arm.items():
        if arm == "direct":
            print(group[0])
        else:
            assert len(group) == 3
            print(arm, *[round(mean(r[i] for r in group), 1) for i in [4, 5, 6, 7, 10]])
    for seed in range(301001, 301004):
        name = next(
            p[1][:-6] for p in rows(root / "students.sha256") if str(seed) in p[1]
        )
        print(name, dev[f"parent-{seed}"], next(r for r in report if r[0] == name))


def matches():
    starts = (root / "openings.txt").read_text().splitlines()
    assert len(set(map(key, starts))) == len(starts) == 512
    summary = []
    for model in ["direct"] + [s[:-6] for h, s in rows(root / "students.sha256")]:
        a, n, b, k, w, d, lost, bits, *games = (
            (root / f"match-{model}.txt").read_text().split()
        )
        assert (a, n, b, k) == ("ARENA", "0", model, "0")
        assert [int(w), int(d), int(lost)] == [bits.count(str(i)) for i in (2, 1, 0)]
        assert len(games) == len(bits) == 1024
        pts = [
            ref["check_game"](i, g, int(bits[i]), starts) for i, g in enumerate(games)
        ]
        scores = ref["score"](pts)
        if model == "direct":
            parent = scores
        delta = [a - b for a, b in zip(scores, parent, strict=True)]
        line = [model, lost, d, w, *ref["interval"](scores), *ref["interval"](delta)]
        print(*line)
        summary.append(line)
    save(
        "scores.csv",
        "model wins draws losses pct low high change_pp change_low change_high",
        summary,
    )


def retention():
    logs = rows(root / "guarantees.txt")
    labels = dict(rows(root / "referee.txt"))
    seen = set()
    for s, *data in logs:
        assert (
            len(data) == 12 and "W" in labels[s] and len(s) >= 20 and key(s) not in seen
        )
        seen.add(key(s))
        for i in range(0, 12, 3):
            flag, n, trace = data[i : i + 3]
            assert 0 < int(n) <= 5000000 and flag in "WF"
            if flag == "W":
                assert trace == "-"
            else:
                line = s + "".join(str(int(a) - 1) for a in trace)
                assert winner(line) in (None, 1 - len(s) % 2)
    result = []
    for i, name in enumerate(
        ["direct"] + [s[:-6] for h, s in rows(root / "students.sha256")]
    ):
        counts = measure(
            [r[1 + 3 * i] == "W" for r in logs], [r[1] == "W" for r in logs]
        )
        result.append([name, *counts, counts[0] - counts[1], len(logs)])
        print("Guarantees", result[-1])
    save("retention.csv", "name guaranteed acquired lost retained roots", result)


if __name__ == "__main__":
    panels()
    matches()
    retention()
