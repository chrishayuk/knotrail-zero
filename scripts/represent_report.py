"""Fixed examination. Cluster point scores by opening and preserve pairing."""

from pathlib import Path
import json
import runpy
import numpy as np
from privileged_data import key, split, lab as old
from represent_data import root
from represent_models import entrants, panels, check, curves, primary, baseline, prior
from represent_structure import table

ref = runpy.run_path("scripts/cup-audit.py")
interval = ref["interval"]


def games(seen):
    starts = (root / "openings.txt").read_text().splitlines()
    assert len(starts) == len(set(map(key, starts))) == 512
    assert not set(map(key, starts)) & seen
    opponent = {}
    raw = {}
    clean = {}
    for line in (root / "matches.txt").read_text().splitlines():
        a, n, m, k, w, d, lost, p, *seq = line.split()
        assert (a, n, k) == ("ARENA", "0", "0") and m not in raw
        assert len(seq) == len(p) == 1024 and [int(w), int(d), int(lost)] == [
            p.count(v) for v in "210"
        ]
        raw[m] = []
        clean[m] = []
        for i, s in enumerate(seq):
            raw[m].append(ref["check_game"](i, s, int(p[i]), starts))
            clean[m].append(not any(key(s[:t]) in seen for t in range(6, len(s))))
            for t in range(6 + i % 2, len(s), 2):
                assert opponent.setdefault(s[:t], s[t]) == s[t]
    assert list(raw) == entrants
    print(
        "verified",
        sum(map(len, raw.values())),
        "games,",
        len(opponent),
        "distinct opponent prefixes",
    )
    scores = {name: ref["score"](v) for name, v in raw.items()}
    output = []
    for name, x in scores.items():
        shared = np.array([clean[name], clean[baseline]]).reshape(2, -1, 2).all((0, 2))

        def delta(m):
            return [a - b for a, b in zip(x, scores[m], strict=True)]

        output.append(
            [
                name,
                *[raw[name].count(i) for i in (2, 1, 0)],
                *interval(x),
                *interval(delta(baseline)),
                *interval(delta(prior[0])),
                *interval(delta(prior[1])),
                shared.sum(),
                *interval(np.array(x)[shared].tolist()),
                *interval(np.array(delta(baseline))[shared].tolist()),
            ]
        )
    table(
        "scores",
        "name wins draws losses pct low high vs_whole low_whole high_whole vs_exact low_exact high_exact vs_visits low_visits high_visits clean_pairs clean_pct clo chi clean_delta dlo dhi",
        output,
    )
    table(
        "paired",
        "start " + " ".join(entrants),
        [[s, *[scores[m][i] for m in entrants]] for i, s in enumerate(starts)],
    )
    return opponent


def read(name):
    data = dict(r.split() for r in (old / f"{name}.txt").read_text().splitlines())
    return list(data), np.array(
        [["XLDW".index(c) - 1 for c in v] for v in data.values()]
    )


def moves(file):
    return {
        name: np.array(list(map(int, s)))
        for name, s in (r.split() for r in (root / file).read_text().splitlines())
    }


def report():
    for name in ("players", "tables", "arena", "examples"):
        check(root / (name + ".sha256"))
    train, held = split()
    seq, y = read("fit")
    seen = set(map(key, seq))
    opp = games(seen)
    h, z = read("holdout")
    p = json.loads((Path("work/crossover") / "pons.json").read_text())["positions"]
    t = np.array([r["scores"] for r in p])
    assert h == held and not seen.intersection(map(key, held)) and t.shape == (6705, 7)
    assert not seen.intersection(key(r["moves"]) for r in p)
    public = np.where(t == -1000, -1, 1 + np.sign(t))
    allmoves = moves("decisions.txt")
    assert list(allmoves) == panels
    opponent, av = read("represent-arena")
    exam = moves("arena-actions.txt")
    assert list(exam) == entrants
    exam["ARENA"] = np.array(
        list(map(int, (root / "opponent.txt").read_text().strip()))
    )
    assert all(
        key(s) not in seen and opp[s] == str(a)
        for s, a in zip(opponent, exam["ARENA"], strict=True)
    )
    rows = []
    changes = []
    positions = {s: i for i, s in enumerate(seq)}
    original = {
        m: line
        for m, line in (
            r.split()
            for r in Path("results/privileged/decisions.txt").read_text().splitlines()
        )
    }

    def measure(pop, name, lines, v, a, reference):
        assert len(v) == len(a) == len(lines) == len(reference)
        best = v.max(1)
        got = v[np.arange(len(a)), a]
        then = v[np.arange(len(a)), reference]
        assert (got >= 0).all()
        consequential = ((v >= 0) & (v < best[:, None])).any(1)
        ok = got == best
        before = then == best
        depth = np.array(list(map(len, lines)))
        groups = {"all": np.ones(len(v), bool)}
        if pop != "fit":
            groups.update(
                {
                    "6-11": depth < 12,
                    "12-19": (depth >= 12) & (depth < 20),
                    "20+": depth >= 20,
                }
            )
        for group, mask in groups.items():
            c = mask & consequential
            if not c.any():
                continue
            rows.append(
                [
                    pop,
                    name,
                    group,
                    mask.sum(),
                    (mask & ok).sum(),
                    round(100 * ok[mask].mean(), 4),
                    c.sum(),
                    (c & ok).sum(),
                    round(100 * ok[c].mean(), 4),
                    *(
                        np.sum(mask & (best == i) & (got == j))
                        for i, j in [(2, 1), (2, 0), (1, 0)]
                    ),
                ]
            )
            changes.append(
                [
                    pop,
                    name,
                    group,
                    c.sum(),
                    (c & (a != reference)).sum(),
                    (c & ~before & ok).sum(),
                    (c & before & ~ok).sum(),
                    (c & ~before & ~ok).sum(),
                ]
            )

    cut = len(seq)
    for m, pred in allmoves.items():
        assert len(pred) == len(seq) + len(h) + len(p)
        if m in prior:
            assert "".join(map(str, pred)) == original[m]
        limit = int(m.split("-")[1]) if m in curves else 1024
        ix = np.array(
            [positions[f[1]] for _, _, r in train if int((f := r.split())[0]) < limit]
        )
        measure("fit", m, [seq[i] for i in ix], y[ix], pred[ix], allmoves[primary][ix])
        measure("held", m, h, z, pred[cut:-6705], allmoves[primary][cut:-6705])
        measure(
            "public",
            m,
            [r["moves"] for r in p],
            public,
            pred[-6705:],
            allmoves[primary][-6705:],
        )
    for m, pred in exam.items():
        measure("fresh", m, opponent, av, pred, exam[primary])
    table(
        "accuracy",
        "population name plies n correct pct consequential optimal conditional_pct win_draw win_loss draw_loss",
        rows,
    )
    table(
        "relative",
        "population name plies consequential different_moves gains_vs_recursive losses_vs_recursive both_wrong",
        changes,
    )


if __name__ == "__main__":
    report()
