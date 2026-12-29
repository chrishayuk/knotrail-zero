"""Check every transcript with the independent grid referee and report transfer."""

from pathlib import Path
import csv
import io
import json
import runpy
import numpy as np
from privileged_data import root, lab, save, key, split, digest
from privileged_transfer import primary

ref = runpy.run_path("scripts/cup-audit.py")
interval = ref["interval"]


def table(file, header, rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(root / (file + ".csv"), out.getvalue())


def games(names, seen):
    starts = (root / "openings.txt").read_text().splitlines()
    assert len(set(map(key, starts))) == len(starts) == 1024
    assert not seen.intersection(map(key, starts))
    arena = {}
    points = {}
    clean = {}
    for row in (root / "matches.txt").read_text().splitlines():
        a, n, b, m, w, d, lost, p, *lines = row.split()
        assert (a, n, m) == ("ARENA", "0", "0") and b not in points
        assert len(lines) == len(p) == 2048 and [int(w), int(d), int(lost)] == [
            p.count(j) for j in "210"
        ]
        points[b] = []
        clean[b] = []
        for j, s in enumerate(lines):
            points[b].append(ref["check_game"](j, s, int(p[j]), starts))
            clean[b].append(not any(key(s[:t]) in seen for t in range(6, len(s))))
            for i in range(6 + j % 2, len(s), 2):
                assert arena.setdefault(s[:i], s[i]) == s[i]
    print(
        "checked", sum(map(len, points.values())), "games,", len(arena), "ARENA choices"
    )
    assert names == list(points)
    scores = {k: ref["score"](v) for k, v in points.items()}
    masks = {k: np.array(v).reshape(-1, 2).all(1) for k, v in clean.items()}
    common = np.array(list(masks.values())).all(0)
    rows = []
    for name, p in points.items():
        x = scores[name]
        mask = masks[name]

        def delta(other):
            return interval([a - b for a, b in zip(x, scores[other], strict=True)])

        visits = "visits-480-pool" if "-480-" in name else "visits-576-pool"
        search = visits.replace("visits", "search")
        rows.append(
            [
                name,
                *[p.count(i) for i in (2, 1, 0)],
                *interval(x),
                *delta("direct"),
                *delta(visits),
                *delta(search),
                mask.sum(),
                *interval(np.array(x)[mask].tolist()),
                common.sum(),
                *interval(np.array(x)[common].tolist()),
            ]
        )
    table(
        "scores",
        "name wins draws losses score low high vs_parent plo phi vs_visits vlo vhi vs_search slo shi clean_pairs clean_score clo chi common_pairs common_score allo allhi",
        rows,
    )


def actions(file):
    return dict(r.split() for r in (root / file).read_text().splitlines())


def read(file):
    rows = dict(r.split() for r in (lab / file).read_text().splitlines())
    return list(rows), np.array(
        [["XLDW".index(c) - 1 for c in v] for v in rows.values()]
    )


def panels(names, train, held):
    seq, y = read("fit.txt")
    h, z = read("holdout.txt")
    assert h == held
    assert seq == list(dict.fromkeys(line.split()[1] for _, _, line in train))
    pub = json.loads(Path("work/crossover/pons.json").read_text())["positions"]
    s = np.array([r["scores"] for r in pub])
    assert s.shape == (6705, 7)
    exact = np.where(s == -1000, -1, 1 + np.sign(s))
    positions = seq + h + [r["moves"] for r in pub]
    truth = np.vstack([y, z, exact])
    raw = actions("decisions.txt")
    assert list(raw) == names
    arena, av = read("arena.txt")
    external = actions("arena-actions.txt")
    rows = []
    idx = {a: i for i, a in enumerate(seq)}

    def measure(group, name, strings, t, a, phases=False):
        assert len(strings) == len(a) == len(t)
        best = t.max(1)
        got = t[np.arange(len(a)), a]
        assert np.all(got >= 0)
        eligible = ((t >= 0) & (t < best[:, None])).any(1)
        depth = np.array(list(map(len, strings)))
        groups = {"all": np.ones(len(t), bool)}
        if phases:
            groups.update(
                {
                    "6-11": depth < 12,
                    "12-19": (depth >= 12) & (depth < 20),
                    "20+": depth >= 20,
                }
            )
        for phase, take in groups.items():
            c = take & eligible

            def count(b, v):
                return int((take & (best == b) & (got == v)).sum())

            rows.append(
                [
                    group,
                    name,
                    phase,
                    take.sum(),
                    ((best == got) & take).sum(),
                    round(100 * (best == got)[take].mean(), 4),
                    c.sum(),
                    ((best == got) & c).sum(),
                    round(100 * (best == got)[c].mean(), 4),
                    count(2, 1),
                    count(2, 0),
                    count(1, 0),
                ]
            )

    for name, moves in raw.items():
        a = np.array(list(map(int, moves)))
        assert len(a) == len(positions)
        seed = name.rsplit("-", 1)[-1]
        ii = np.array(
            [
                idx[line.split()[1]]
                for k, _, line in train
                if not seed.isdigit() or k == int(seed)
            ]
        )
        measure("fit", name, [seq[i] for i in ii], truth[ii], a[ii])
        measure("held", name, h, z, a[len(seq) : len(seq) + len(h)], True)
        measure("public", name, positions[-6705:], exact, a[-6705:])
        if name == "direct":
            assert rows[-1][4] == 4924
    for name, moves in external.items():
        measure("arena", name, arena, av, np.array(list(map(int, moves))), True)
    table(
        "accuracy",
        "population name plies n correct pct consequential optimal conditional_pct win_draw win_loss draw_loss",
        rows,
    )


if __name__ == "__main__":
    names = []
    for f in ("diagnostics.sha256", "arena.sha256"):
        for line in (root / f).read_text().splitlines():
            h, p = line.split()
            file = Path(p)
            assert digest(file) == h
            if file.suffix in {".diagnostic", ".model"}:
                names.append(file.stem)
    assert primary in names
    train, held = split()
    games(names, {key(line.split()[1]) for _, _, line in train})
    panels(names, train, held)
