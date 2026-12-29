"""Apply the same readouts and same decision list to each label condition."""

import io
import sys
from represent2_label_repeat import seeds, types

import numpy as np

from privileged_data import save
from represent2_depth import lab, root
from represent2_labels import names
from represent2_report import grouped, source, ci, ref
from represent2_scores import table
from represent_models import check
from represent2_exam import (
    config,
    Diagnostic,
    populations,
    proof_cases,
    verify,
    challenge,
    FixedArena,
)


def main(repeat):
    stem = "orders" if repeat else "label"
    if repeat:
        check(root / "orders.sha256")
    cfg = config()
    check(root / "labels.sha256")
    fixed = cfg["spec"]["rule"]
    data = populations()
    targets = data["public"] + data["fresh"]
    states = [s for s, _ in targets]
    y = np.array([["XLDW".index(c) for c in row] for s, row in targets])
    p = len(data["public"])
    start = len(data["held"])
    best = y.max(1)
    con = ((y > 0) & (y < best[:, None])).any(1)[p:]
    ids = np.array([int(i) for i, _, _ in source()])
    starts = (root / "openings.txt").read_text().splitlines()
    original = {
        r.split()[2]: r for r in (root / "games-arena.txt").read_text().splitlines()
    }
    past = dict(r.split() for r in (root / "decisions.txt").read_text().splitlines())
    proof = list(map(str.split, (root / "proofs.txt").read_text().splitlines()))
    cases = proof_cases()
    arena = FixedArena()
    matches, checks, moves, report, delta = [], [], [], [], []
    groups = []
    arms = [(seed, True) for seed in seeds] if repeat else [(None, False), (None, True)]
    for seed, apply in arms:
        labels = []
        for kind in types:
            assert types == (*names, "set")
            file = str(lab / f"label-{kind}.diag.initial")
            if kind == "set" and not repeat:
                name = "rule" if apply else "mixed"
                line = original[name]
                predictions = past[name][start : start + len(states)]
                wins = {s for k, s, w, *_ in proof if k == name and w == "W"}
                assert cfg["spec"][name] == (fixed if apply else fixed[:2])
            else:
                name = kind + ("-rules" if apply else "-plain")
                if repeat:
                    name = f"order-{kind}-{seed}"
                    file = str(lab / f"{name}.diag.initial")
                learner = Diagnostic(
                    name, [file, *(fixed[1:] if apply else fixed[1:2])]
                )
                predictions = "".join(
                    map(str, learner.choices(states, range(len(states))))
                )
                moves.append(name + " " + predictions + "\n")
                wins = set()
                for s, w, n, path in verify(learner, cases):
                    if w == "W":
                        wins.add(s)
                    else:
                        assert (
                            w == "F"
                            and path.startswith(s)
                            and ref["winner"](path) != len(s) % 2
                        )
                    checks.append(f"{name} {s} {w} {n} {path}\n")
                f = io.StringIO()
                challenge(arena, learner, starts, f)
                line = f.getvalue()
                matches.append(line)
            got = y[np.arange(len(y)), list(map(int, predictions))]
            assert min(got) > 0
            ok = (got == best).astype(int)
            pts, *games = line.split()[7:]
            assert len(games) == len(pts) == 1024
            results = np.array(
                ref["score"](
                    [
                        ref["check_game"](i, s, int(c), starts)
                        for i, (s, c) in enumerate(zip(games, pts, strict=True))
                    ]
                )
            )
            report.append(
                [
                    name,
                    kind,
                    int(apply),
                    *ci(results),
                    100 * ok[:p].mean(),
                    *grouped(ok[p:], con, ids),
                    len(wins),
                ]
            )
            print(report[-1], flush=True)
            for base, scores, correct, proofset in labels:
                delta.append(
                    [
                        name,
                        base,
                        *ci(results - scores),
                        100 * (ok[:p] - correct[:p]).mean(),
                        *grouped((ok - correct)[p:], con, ids),
                        len(wins - proofset),
                        len(proofset - wins),
                    ]
                )
            labels.append((name, results, ok, wins))
        groups.append(labels)
    arena.close()
    if repeat:
        rows = []
        for a, b in ((1, 0), (2, 1), (2, 0)):
            x, y = [
                np.mean([g[a][i] - g[b][i] for g in groups], axis=0) for i in [1, 2]
            ]
            rows.append(
                [
                    types[a],
                    types[b],
                    *ci(x),
                    100 * y[:p].mean(),
                    *grouped(y[p:], con, ids),
                ]
            )
        table(
            "orders-mean",
            "candidate baseline pct low high public fresh fresh_lo fresh_hi",
            rows,
        )

    table(
        stem + "-results",
        "name label prefix pct low high public fresh fresh_lo fresh_hi guaranteed",
        report,
    )
    table(
        stem + "-delta",
        "candidate baseline pct low high public fresh fresh_lo fresh_hi added lost",
        delta,
    )
    for k, records in (("moves", moves), ("games", matches), ("proofs", checks)):
        save(root / (stem + "-" + k + ".txt"), "".join(records))


if __name__ == "__main__":
    main(sys.argv[1:] == ["repeat"])
