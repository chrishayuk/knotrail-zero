"""Score post-fit unlabelled decisions. All strategic annotations live here."""

import csv
import gzip
from pathlib import Path
import sys
import numpy as np
from reversi_audit import check, interval, save, root

lab = Path("work/iii")
ids = ["empty"] + [
    f"{s}.{i}" for s in [64, 256, 1024] for i in [421021, 421022, 421023]
]


def visit(ids, source="othello.obs", dest="probe.csv"):
    raw = np.loadtxt(lab / source, dtype=np.uint64)
    game, t, me, them, a, top, gain, reply, passed = raw.T
    starts = np.r_[0, np.flatnonzero((game[1:] != game[:-1]) | (t[1:] != t[:-1])) + 1]
    assert len(np.unique(game)) == 256
    nn = np.diff(np.r_[starts, len(game)])
    assert min(nn) >= 2
    border = (a % 8 == 0) | (a % 8 == 7) | (a // 8 == 0) | (a // 8 == 7)
    corner = np.isin(a, [0, 7, 56, 63])
    near = np.zeros(len(a), bool)
    for p in [0, 7, 56, 63]:
        vacant = ((me | them) & np.uint64(1 << p)) == 0
        near |= vacant & (
            np.maximum(abs(a.astype(int) % 8 - p % 8), abs(a.astype(int) // 8 - p // 8))
            == 1
        )
    rows = []
    for k, name in enumerate(ids):
        mask = (top >> k) & 1
        counts = np.add.reduceat(mask, starts)
        assert min(counts) >= 1
        for part, on in [
            ("all", np.ones(len(nn), bool)),
            ("early", t[starts] < 20),
            ("mid", (t[starts] >= 20) & (t[starts] < 40)),
            ("late", t[starts] >= 40),
        ]:
            for desc, data in [
                ("corner", corner),
                ("edge_else", border & ~corner),
                ("near_vacant", near),
                ("flipped", gain),
                ("replies", reply),
                ("induce_pass", passed),
            ]:
                m = data.astype(float)
                mean = np.add.reduceat(m, starts) / nn
                pick = np.add.reduceat(m * mask, starts) / counts
                allow = on.copy()
                if desc in ["corner", "edge_else", "near_vacant", "induce_pass"]:
                    allow &= (mean > 0) & (mean < 1)
                if not allow.any():
                    continue
                chosen = game[starts][allow].astype(int)
                delta = (pick - mean)[allow]
                g = np.bincount(chosen, weights=delta - delta.mean(), minlength=256)
                d = 1.96 * np.linalg.norm(g) / len(delta) * (256 / 255) ** 0.5
                rows.append(
                    [
                        name,
                        part,
                        desc,
                        int(on.sum()),
                        sum(counts[on] == nn[on]),
                        sum(counts[on] == 1),
                        len(delta),
                        *[
                            round(float(x), 6)
                            for x in [
                                mean[allow].mean(),
                                pick[allow].mean(),
                                delta.mean(),
                                delta.mean() - d,
                                delta.mean() + d,
                            ]
                        ],
                    ]
                )
    save(
        dest,
        "model phase property decisions flat unique relevant uniform top delta lo hi",
        rows,
    )


def duel():
    path = root / "ties.csv.gz"
    if "audit" not in sys.argv:
        packed = gzip.compress((lab / "ties.csv").read_bytes(), mtime=0)
        if path.exists():
            assert gzip.decompress(path.read_bytes()) == gzip.decompress(packed)
        else:
            path.write_bytes(packed)
    openers = {}
    z = np.full((2, 10, 256, 2), -1)
    with gzip.open(path, "rt") as f:
        for line in csv.reader(f):
            i, seat, opp, k, pts = map(int, line[:-1])
            text = line[-1]
            assert openers.setdefault(i, text[:16]) == text[:16]
            assert check(text, seat, None) == pts and z[opp // 30, k, i, seat] == -1
            z[opp // 30, k, i, seat] = pts
    assert len(set(openers.values())) == 256 and np.min(z) >= 0
    rows = []
    for opp, scores in zip([0, 30], 25 * z.sum(axis=3), strict=True):
        for name, values in list(zip(ids, scores, strict=True)) + [
            (str(s) + ".mean", scores[i : i + 3].mean(axis=0))
            for s, i in [(64, 1), (256, 4), (1024, 7)]
        ]:
            rows.append(
                [
                    opp,
                    name,
                    *interval(values.tolist()),
                    *interval((values - scores[0]).tolist()),
                ]
            )
    save("ties.csv", "opponent model score lo hi change lo_delta hi_delta", rows)


if "replicate" in sys.argv:
    visit(
        ["empty"] + [f"1024.{i}" for i in range(421081, 421084)],
        "confirm.obs",
        "replicate.csv",
    )
else:
    if "audit" not in sys.argv:
        visit(ids)
    duel()
