"""Recheck match transcripts, strategy identities, competitive and diagnostic actions."""

import json
import runpy
import csv
from pathlib import Path
from hashlib import sha256
from structure_diagnose import seen, key, lines
from investigate_evidence import labels
import numpy as np

root = Path("results/investigate")
ref = runpy.run_path("scripts/cup-audit.py")
names = []
for row in (root / "students.sha256").read_text().splitlines():
    h, file = row.split()
    p = Path(file)
    assert sha256(p.read_bytes()).hexdigest() == h
    if file.endswith(".model"):
        names.append(p.stem)
assert len(names) == 145


def save(name, header, rows):
    with (root / (name + ".csv")).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def delta(a, b):
    return ref["interval"]([x - y for x, y in zip(a, b, strict=True)])


def matches():
    starts = (root / "openings.txt").read_text().splitlines()
    assert len(starts) == 512
    seqs = {}
    points = {}
    for line in (root / "matches.txt").read_text().splitlines():
        a, n, m, k, w, d, lost, p, *games = line.split()
        assert (a, n, k) == ("ARENA", "0", "0")
        assert len(games) == len(p) == 1024
        assert [int(w), int(d), int(lost)] == [p.count(i) for i in "210"]
        for i, s in enumerate(games):
            for t in range(6 + i % 2, len(s), 2):
                assert seqs.setdefault(s[:t], s[t]) == s[t]
        points[m] = [
            ref["check_game"](i, s, int(p[i]), starts) for i, s in enumerate(games)
        ]
    assert list(points) == [m for m in names if m == "direct" or m.endswith("-4")]
    print(len(points) * 1024, "games", len(seqs), "distinct opponent decisions")
    pairs = {m: ref["score"](p) for m, p in points.items()}
    results = []
    for m, p in points.items():
        target = m.split("-", 1)[-1]
        control = "direct" if m == "direct" else "visits-" + target
        arm = m.split("-")[0]
        comparator = {
            "supported": "binary",
            "challenge": "supported",
            "info": "random",
            "carry": "info",
            "random": "uniform",
            "mean": "binary",
        }.get(arm, "visits")
        matched = "direct" if m == "direct" else comparator + "-" + target
        results.append(
            [
                m,
                *[p.count(i) for i in [2, 1, 0]],
                *ref["interval"](pairs[m]),
                *delta(pairs[m], pairs[control]),
                matched,
                *delta(pairs[m], pairs[matched]),
            ]
        )
    save(
        "scores",
        "model wins draws losses score lo hi vs_visits lo_diff hi_diff matched vs_matched lo_matched hi_matched",
        results,
    )


def decisions():
    data = Path("work/crossover/pons.json").read_bytes()
    assert (
        sha256(data).hexdigest()
        == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    scores = np.array([p["scores"] for p in json.loads(data)["positions"]])
    assert scores.shape == (6705, 7)
    cases = [
        r.split() for seed in range(301001, 301004) for r in lines(f"pairs-{seed}.txt")
    ]
    seq = [r[i] for r in cases for i in (0, 3)]
    exact = labels("conflict-labels.txt", seq).astype(float)
    exact[exact < 0] = -np.inf
    assert len(seq) == 618
    public = np.sign(scores) == np.sign(scores.max(1, keepdims=True))
    optimal = exact == exact.max(1, keepdims=True)
    consequential = np.where(np.isfinite(exact), exact, 3).min(1) < exact.max(1)
    teacher = np.array([int(r[i]) for r in cases for i in (1, 4)])
    best = optimal[np.arange(618), teacher]
    preds = dict(r.split() for r in (root / "decisions.txt").read_text().splitlines())
    assert list(preds) == names
    results = []
    for m, actions in preds.items():
        a = np.array(list(map(int, actions)))
        assert len(a) == 6705 + 618
        idx = np.arange(6705), a[:6705]
        assert (scores[idx] != -1000).all()
        correct = public[idx]
        if m == "direct":
            base = correct
            assert base.sum() == 4924
        y = a[6705:]
        assert np.isfinite(exact[np.arange(618), y]).all()
        imitation = y == teacher
        ok = optimal[np.arange(618), y]
        if m == "direct":
            assert ok.sum() == 486
        assert (best & ~ok & imitation).sum() == 0
        assert (ok & imitation & ~best).sum() == 0
        results.append(
            [
                m,
                correct.sum(),
                round(100 * correct.mean(), 4),
                (correct & ~base).sum(),
                (~correct & base).sum(),
                imitation.sum(),
                ok.sum(),
                (ok & consequential).sum(),
                (imitation & ok).sum(),
                (imitation & ~ok).sum(),
                (~imitation & ok & best).sum(),
                (~best & ok).sum(),
                (best & ~ok).sum(),
                ok.reshape(-1, 2).all(1).sum(),
            ]
        )
    save(
        "accuracy",
        "model public percent gained lost imitated optimal consequential imitated_optimal imitated_suboptimal different_equally_good rescued surrendered pairs_optimal",
        results,
    )


def retention():
    used = set().union(*(seen(s) for s in range(301001, 301004)))
    original = lines("proofs.txt")
    new = (root / "proofs.txt").read_text().splitlines()
    assert len(new) == len(original) == 4564
    results = []
    for group in ("original", "fresh"):
        wins = {m: set() for m in names}
        roots = set()
        for line, prior in zip(new, original, strict=True):
            panel, s, flags = line.split()
            assert [panel, s, flags[0]] == prior.split()[:3]
            assert len(flags) == len(names) and set(flags) <= set("WF")
            if panel != group or (panel == "fresh" and key(s) in used):
                continue
            assert key(s) not in roots
            roots.add(key(s))
            for m, c in zip(names, flags, strict=True):
                if c == "W":
                    wins[m].add(s)
        base = wins["direct"]
        assert (len(roots), len(base)) == (
            (3122, 1556) if group == "original" else (1376, 534)
        )
        for m, v in wins.items():
            if m == "direct":
                continue
            arm, width, seed, stage = m.split("-")
            if (
                arm not in ["visits", "binary", "supported", "info", "carry"]
                and stage == "4"
            ):
                history = [base]
            else:
                history = [base] + [
                    wins[f"{arm}-{width}-{seed}-{k}"] for k in range(1, int(stage))
                ]
            prior = history[-1]
            ever = set().union(*history)
            results.append(
                [
                    group,
                    m,
                    len(v),
                    len(v & base),
                    len(v - base),
                    len(base - v),
                    len(v - prior),
                    len(prior - v),
                    len(v - ever),
                    len((v & ever) - prior),
                    len(v.intersection(*history)),
                ]
            )
    save(
        "strategies",
        "panel model wins retained acquired lost gain_step loss_step first_seen recovered continuous",
        results,
    )


if __name__ == "__main__":
    matches()
    decisions()
    retention()
