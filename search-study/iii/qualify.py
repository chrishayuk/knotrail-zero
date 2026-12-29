"""Frozen Direct players under independent assessment, outside the learner."""

from pathlib import Path
import json
import sys
import subprocess
import runpy
import numpy as np
from compose import data, make, apply, row_values, table, lab, out, evaluate
from spend import interval

binpath = "search-study/target/release/search-study"
h = json.loads((out / "fit.json").read_text())["a"]
a, op, b = h["signed"][0]
plans = {
    "entry": [],
    "left": [[a, 0, 0]],
    "right": [[b, 0, 0]],
    **{f"step{i}": h["signed"][:i] for i in range(1, 6)},
    "positive": h["unsigned"],
    "cautious": h["conservative"],
    "primitive": h["counts"],
}


def code(p):
    return ";".join(",".join(map(str, row)) for row in p) or "-"


def run(p, mode, seq):
    return subprocess.check_output(
        [binpath, "relations", mode, code(p)],
        input="".join(s + "\n" for s in seq),
        text=True,
    ).splitlines()


def moves(p, seq):
    return np.array(list(map(int, run(p, "act", seq))))


def tests():
    results = []
    costs = []
    for stage in ["fresh", "shift"]:
        evaluate(stage)
        n, o, y, e, f = data(stage)
        m = make(f)
        m = np.concatenate([m, m ^ 127])
        vals, choices = row_values(o, y)
        seq = (lab / f"{stage}.features.in").read_text().splitlines()
        best = y.max(axis=1)
        rows = np.arange(len(o))
        initial = vals[e, rows]
        for name, p in plans.items():
            mask = apply(m, p, e)
            v = vals[mask, rows]
            a = choices[mask, rows]
            assert (moves(p, seq) == a).all()
            results.append(
                [
                    stage,
                    name,
                    len(seq),
                    int((v == best).sum()),
                    int((v > initial).sum()),
                    int((v < initial).sum()),
                    *interval(seq, ((v == best).astype(int) - (initial == best))),
                ]
            )
            if stage == "fresh":
                calls = run(p, "cost", seq[:3000])
                costs.append(
                    [name, len(p), len(code(p)), *[float(c.split()[1]) for c in calls]]
                )
    table("qualification.csv", "set arm n optimal gains losses delta_pp lo hi", results)
    if (out / "cost.csv").exists():
        # Keep recorded measurements intact. Clocks vary on a new run.
        import csv

        with (lab / "replay-cost.csv").open("w") as stream:
            csv.writer(stream).writerows(costs)
    else:
        table("cost.csv", "arm clauses bytes compiled1 raw1 raw2 compiled2", costs)


def proof():
    sys.path.insert(0, "neural")
    from player import position, result

    n, *_ = data("verify")
    seq = [
        s
        for s, t in zip(
            (lab / "verify.features.in").read_text().splitlines(), n, strict=True
        )
        if 24 <= len(s) <= 28 and t >= 2
    ][:384]
    assert len(seq) == 384
    results = []
    records = []
    base = None
    for name, p in plans.items():
        proof = run(p, "proof", seq)
        replay = []
        checks = []
        status = []
        for s, row in zip(seq, proof, strict=True):
            key, z, n, *rest = row.split()
            assert s == key and 0 < int(n) <= 4096
            status.append(z)
            records.append([name, key, z, n, *[rest[0] if rest else ""]])
            if z in "LD":
                (suffix,) = rest
                for j in range(0, len(suffix), 2):
                    replay.append(key + suffix[:j])
                    checks.append(int(suffix[j]))
                w = position(key + suffix)
                assert result(w) == (0 if z == "D" else -1) and (
                    z == "D" or len(suffix) % 2 == 0
                )
        assert (moves(p, replay) == checks).all()
        current = np.array(status)
        if base is None:
            base = current
        success = current == "W"
        prior = base == "W"
        resolved = (current != "?") & (base != "?")
        results.append(
            [
                name,
                len(seq),
                sum(success),
                sum(current == "?"),
                sum(success & prior),
                sum(success & ~prior & resolved),
                sum(prior & ~success & resolved),
                sum(success & (base == "?")),
                sum(prior & (current == "?")),
            ]
        )
    table("proofs.csv", "arm position outcome calls refutation", records)
    table(
        "retention.csv",
        "arm n wins unknown retained restored lost new_unresolved prior_unresolved",
        results,
    )


def duel():
    sys.path.insert(0, "neural")
    from external import ArenaNet, direct
    from player import position, result
    import torch

    torch.set_num_interop_threads(1)
    net = ArenaNet()
    tests = runpy.run_path("scripts/cup-audit.py")
    starts = (lab / "final.txt").read_text().splitlines()[:128]
    results = []
    buf = []
    cache = {}
    for against in ["uct", "arena"]:
        ref = None
        for name, p in plans.items():
            games = [s for s in starts for _ in range(2)]
            for ply in range(6, 42):
                pending = [
                    j for j, s in enumerate(games) if result(position(s)) is None
                ]
                for turn in [0, 1]:
                    batch = [j for j in pending if (j + ply) % 2 == turn]
                    if not batch:
                        continue
                    seq = [games[j] for j in batch]
                    if turn:
                        acts = moves(p, seq)
                    elif against == "arena":
                        unseen = [s for s in seq if s not in cache]
                        if unseen:
                            cache.update(zip(unseen, direct(net, unseen), strict=True))
                        acts = [cache[s] for s in seq]
                    else:
                        seeds = [f"{560000 + j * 50 + ply} {games[j]}" for j in batch]
                        acts = list(map(int, run([], "uct", seeds)))
                    for j, c in zip(batch, acts, strict=True):
                        games[j] += str(c)
            pts = []
            for j, s in enumerate(games):
                z = 1 + result(position(s)) * (-1) ** ((j + len(s)) % 2)
                score = tests["check_game"](j, s, z, starts)
                pts.append(score)
                buf.append([against, name, j, s, score])
            pairs = tests["score"](pts)
            if ref is None:
                ref = pairs
            results.append(
                [
                    against,
                    name,
                    *[pts.count(i) for i in [2, 1, 0]],
                    *tests["interval"](pairs),
                    *tests["interval"](
                        [x - y for x, y in zip(pairs, ref, strict=True)]
                    ),
                ]
            )
            print(results[-1], flush=True)
    table("games.csv", "opponent player id game points_twice", buf)
    table("matches.csv", "opponent player W D L pct lo hi delta low high", results)


def panel():
    src = json.loads(Path("work/crossover/pons.json").read_text())["positions"]
    seq = [r["moves"] for r in src]
    lines = []
    for name, p in plans.items():
        acts = moves(p, seq)
        correct = np.array(
            [
                int(np.sign(r["scores"][c]) == np.sign(max(r["scores"])))
                for c, r in zip(acts, src, strict=True)
            ]
        )
        if name == "entry":
            assert sum(correct) == 5973
            entry = correct
        lines.append(
            [
                name,
                sum(correct),
                sum(correct > entry),
                sum(entry > correct),
                round(100 * correct.mean(), 4),
            ]
        )
    table("exam.csv", "player correct gained lost pct", lines)


for op in sys.argv[1:]:
    {"qualify": tests, "proof": proof, "duel": duel, "panel": panel}[op]()
