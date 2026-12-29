"""Separate post-championship replication of the score refit."""

import io
import runpy
import numpy as np
from privileged_data import key, save
from represent_exam import player, challenge, FixedArena, assess, cases
from represent_models import check, root, prior
from represent_report import read, moves
from represent_structure import table


def extra():
    for f in ("players", "tables", "local", "arena"):
        check(root / (f + ".sha256"))
    ref = runpy.run_path("scripts/cup-audit.py")
    interval = ref["interval"]
    starts = (root / "followup-openings.txt").read_text().splitlines()
    seq, y = read("fit")
    keys = set(map(key, starts))
    assert len(keys) == 256
    assert not keys.intersection(key(s[:6]) for s in seq)
    assert not keys.intersection(
        map(key, (root / "openings.txt").read_text().splitlines())
    )
    names = [
        prior[1],
        "local",
        "whole",
        "recursive",
        "refit-local",
        "refit-whole",
        "refit-recursive",
    ]
    arena = FixedArena()
    out = io.StringIO()
    for m in names:
        challenge(arena, player(m), starts, out)
    save(root / "extra-games.txt", out.getvalue())
    scores = {}
    rows = []
    for line in out.getvalue().splitlines():
        a, n, m, k, w, d, lost, p, *games = line.split()
        assert (a, n, k) == ("ARENA", "0", "0") and len(games) == len(p) == 512
        assert [int(w), int(d), int(lost)] == [p.count(v) for v in "210"]
        pts = [ref["check_game"](i, s, int(p[i]), starts) for i, s in enumerate(games)]
        x = ref["score"](pts)
        scores[m] = x

        def delta(b):
            return interval([a - z for a, z in zip(x, scores[b], strict=True)])

        rows.append(
            [
                m,
                *[pts.count(i) for i in [2, 1, 0]],
                *interval(x),
                *delta(prior[1]),
                *delta(m.removeprefix("refit-")),
            ]
        )
    assert list(scores) == names
    table(
        "extra-scores",
        "name wins draws losses score lo hi vs_visits vlo vhi vs_initial ilo ihi",
        rows,
    )
    h, z = read("holdout")
    opp, v = read("represent-arena")
    public = cases()
    panel = np.array([r["scores"] for r in public])
    q = np.where(panel == -1000, -1, np.sign(panel) + 1)
    lines = seq + h + [r["moves"] for r in public] + opp
    assess("extra-actions.txt", lines, ["refit-local"])
    pred = moves("extra-actions.txt")["refit-local"]
    offset = 0
    acc = []
    for name, t in [("fit", y), ("held", z), ("public", q), ("fresh", v)]:
        ix = np.arange(len(t))
        if name == "fit":
            lut = {s: i for i, s in enumerate(seq)}
            from privileged_data import split

            ix = np.array([lut[r.split()[1]] for _, _, r in split()[0]])
        val = t[ix, pred[ix + offset]]
        assert (val >= 0).all()
        best = t[ix].max(1)
        eligible = ((t[ix] >= 0) & (t[ix] < best[:, None])).any(1)
        ok = val[eligible] == best[eligible]
        acc.append([name, eligible.sum(), ok.sum(), round(100 * ok.mean(), 4)])
        offset += len(t)
    assert offset == len(pred)
    table("extra-local", "population consequential optimal pct", acc)


if __name__ == "__main__":
    extra()
