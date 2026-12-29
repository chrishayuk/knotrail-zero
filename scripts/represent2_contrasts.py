"""Descriptive contrasts. The only primary contrast is defined in protocol.md."""

import csv
import numpy as np
from represent2_report import ci, grouped, source
from represent2_depth import lab, root
from represent2_scores import table
from represent_models import check

comparisons = [
    ("primary", "refit-local"),
    ("primary", "matched-0"),
    ("primary", "ungated"),
    ("primary", "net-reflection"),
    ("primary", "net-307011"),
    ("runner", "primary"),
    ("rule", "primary"),
    ("rule", "net-reflection"),
    ("rule", "mixed"),
    ("runner", "runner-plain"),
    ("spread", "raw"),
    ("spread", "unshared"),
    ("spread", "shuffle"),
    ("spread", "noisy"),
    ("thin", "spread"),
    ("thin", "raw"),
    ("thin", "rule"),
    ("repeat-1", "matched-1"),
    ("repeat-2", "matched-2"),
    ("self-307051", "own-match-307051"),
    ("self-307052", "own-match-307052"),
    ("self-307051", "own-raw-307051"),
    ("self-307052", "own-raw-307052"),
    ("self-307051", "frozen-direct"),
    ("self-307052", "frozen-direct"),
]


def run():
    check(root / "players.sha256")
    rows = []
    for test in ["arena", "mcts"]:
        samples = list(csv.DictReader((root / ("pairs-" + test + ".csv")).open()))
        scores = {
            k: np.array([float(z[k]) for z in samples])
            for k in samples[0]
            if k != "opening"
        }
        for k, t in comparisons:
            rows.append([test, k, t, *ci(scores[k] - scores[t])])
        for label, subset in [
            (
                "replicas",
                [
                    ("primary", "matched-0"),
                    ("repeat-1", "matched-1"),
                    ("repeat-2", "matched-2"),
                ],
            ),
            (
                "visits",
                [(f"self-{seed}", f"own-match-{seed}") for seed in (307051, 307052)],
            ),
        ]:
            rows.append(
                [
                    test,
                    label,
                    "raw",
                    *ci(
                        np.mean(
                            [scores[k] - scores[t] for k, t in subset],
                            axis=0,
                        )
                    ),
                ]
            )
    table("contrasts", "opponent candidate reference pct lower upper", rows)
    game = [int(j) for j, _, s in source()]
    ids = np.array(game)
    outcomes = [
        v for s, v in map(str.split, (lab / "outcomes.txt").read_text().splitlines())
    ]
    y = np.array([["XLDW".index(c) for c in v] for v in outcomes])
    best = y.max(1)
    con = ((y > 0) & (y < best[:, None])).any(1)
    start = len((lab.parent / "privileged/holdout.txt").read_text().splitlines()) + 6705
    wins = {}
    for name, text in map(str.split, (root / "decisions.txt").read_text().splitlines()):
        a = np.array(list(map(int, text[start : start + len(ids)])))
        wins[name] = (y[np.arange(len(y)), a] == best).astype(int)
    table(
        "paired-positions",
        "candidate reference pct low high",
        [[k, t, *grouped(wins[k] - wins[t], con, ids)] for k, t in comparisons],
    )
    # Minimal historical counterexample to the extra 128-game inferred absence.
    from represent2_mine import samples
    from represent2_replay import geometry
    from represent2_audit import select

    blocks = samples()
    extra = select("128", 361) - select("full", 2938)
    report = []
    for m in sorted(extra):
        edges = geometry(m.to_bytes(8, "little"))
        for (seed, i), s in blocks.items():
            h = [0] * 7
            planes = [set(), set()]
            for j, x in enumerate(map(int, s)):
                planes[j % 2].add(x + 7 * h[x])
                h[x] += 1
            for edge in edges:
                for j, plane in enumerate(planes):
                    if set(edge) <= plane:
                        assert i >= 128
                        report.append(
                            [f"{m:x}", i, seed, s, j, "/".join(map(str, edge))]
                        )
    table("contradictions", "mask game seed line role cells", sorted(report))


if __name__ == "__main__":
    run()
