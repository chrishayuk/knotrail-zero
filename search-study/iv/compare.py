"""Frozen-learner selection, separate development and confirmation panels."""

import csv
import gzip
import hashlib
import io
import json
import random
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "search-study/iii")
from reversi_audit import sym, options, flipped, check, interval

folder = Path("search-study/iv/results")
player = Path("work/iv/port/play")
seeds = list(range(671101, 671107))
model = folder / "frozen.json"


def write(path, raw):
    if path.exists():
        assert path.read_bytes() == raw, path
    else:
        path.write_bytes(raw)


def table(name, header, rows):
    s = io.StringIO()
    writer = csv.writer(s, lineterminator="\n")
    writer.writerow(header.split())
    writer.writerows(rows)
    write(folder / name, s.getvalue().encode())


def roots(extra=False):
    known = set()
    for path in [
        *Path("search-study/iii/records/transfer/s1024").glob("*.exposures"),
        *(folder / str(s) / "roots.txt" for s in seeds),
    ]:
        for r in path.read_text().splitlines():
            a, b = map(int, r.split())
            assert not a & b and (a | b).bit_count() == 20
            known.add(sym(a, b))
    extra_phase = []
    if extra:
        for k in range(3):
            for line in (folder / "channels" / f"{k}.roots").read_text().splitlines():
                known.add(sym(*map(int, line.split())))
        extra_phase = [("channel", 128, 3000), ("repeat", 512, 4000)]
    starts = {}
    for phase, number, offset in [
        ("val", 24, 0),
        ("fit", 128, 1000),
        ("test", 128, 2000),
        *extra_phase,
    ]:
        rng = random.Random(671202 + offset)
        batch = {}
        while len(batch) < number:
            b = {28: 1, 35: 1, 27: -1, 36: -1}
            path = []
            for i in range(16):
                side = (-1) ** i
                ops = options(b, side)
                if not ops:
                    break
                a = rng.choice(ops)
                path.append(a)
                for j in [a, *flipped(b, side, a)]:
                    b[j] = side
            if len(path) != 16 or not options(b, 1):
                continue
            k = sym(*(sum(1 << a for a, m in b.items() if m == who) for who in (1, -1)))
            if k in known:
                continue
            known.add(k)
            batch[len(batch) + offset] = bytes(path).hex()
        starts[phase] = batch
    return starts


def play(seed, phase, batch):
    mode = "validate" if phase == "val" else "test"
    name = folder / str(seed) / f"{phase}.gz"
    if not name.exists():
        assert "run" in sys.argv
        raw = subprocess.check_output(
            [player, mode, str(seed)],
            input="".join(f"{k} {p}\n" for k, p in batch.items()).encode(),
        )
        write(name, gzip.compress(raw, mtime=0))
    expected = range(4) if phase == "val" else [4]
    values = np.full((13, len(expected), len(batch), 2), -1, dtype=int)
    with gzip.open(name, "rt") as f:
        for line in csv.reader(f):
            k, o, seat, i, pts = map(int, line[:-1])
            seq = line[-1]
            assert (
                seq.startswith(batch[k])
                and o in expected
                and check(seq, seat, None) == pts
            )
            j = (i, o if phase == "val" else 0, k - min(batch), seat)
            assert values[j] == -1
            values[j] = pts
    assert values.min() >= 0
    return values


def features(seed, batch):
    matches = play(seed, "val", batch)
    scores = 25 * matches.sum(axis=3).mean(axis=2)
    data = list(csv.DictReader((folder / str(seed) / "trace.csv").open()))
    assert len(data) == 16
    xx = []
    for g in range(1, 5):
        cur = []
        for i in range(4):
            r = data[(g - 1) * 4 + i]
            assert [int(r["generation"]), int(r["arm"])] == [g, i]
            p = (folder / str(seed) / f"{g}-{i}.policy").read_bytes()
            assert len(p) == int(r["bytes"]) and len(p.splitlines()) == int(r["terms"])
            if i == 0:
                assert p == (
                    (folder / str(seed) / f"{g - 1}-1.policy").read_bytes()
                    if g > 1
                    else b""
                )
            idx = (
                0
                if g == 1 and i == 0
                else (g - 2) * 3 + 1
                if i == 0
                else (g - 1) * 3 + i
            )
            cur.append([float(r["terms"]), float(r["kl"]), *scores[idx], g])
        xx.append(cur)
    return np.array(xx)


def ids(g):
    return [0 if g == 0 else 3 * g - 2, 3 * g + 1, 3 * g + 2, 3 * g + 3]


def freeze(xs, ys):
    x = np.vstack([a[:, 1:, :].reshape(-1, 7) for a in xs])
    y = np.concatenate([a[1:].mean(axis=1) for a in ys])
    mu = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale == 0] = 1
    z = (x - mu) / scale
    w = np.linalg.solve(z.T @ z + np.eye(7) * 10, z.T @ (y - y.mean())) / scale
    return {
        "features": ["terms", "kl", "older", "strong", "weak", "uct10", "generation"],
        "weight": w.tolist(),
        "bias": float(y.mean() - mu @ w),
    }


def choices(a, m):
    return dict(
        parent=0,
        default=1,
        loss=int(a[:, 1].argmin()),
        diverse=int(a[:, 2:6].mean(axis=1).argmax()),
        learned=int((a @ np.array(m["weight"]) + m["bias"]).argmax()),
    )


def run():
    panels = roots()
    table(
        "panels.csv",
        "phase id moves",
        [(k, i, s) for k, b in panels.items() for i, s in b.items()],
    )
    scores = {}
    xx = {}
    menu = []
    selections = []
    for phase, streams in [("fit", seeds[:3]), ("test", seeds[3:])]:
        for s in streams:
            xx[s] = features(s, panels["val"])
        if phase == "test":
            m = json.loads(model.read_text())
            for s in streams:
                for g, opts in enumerate(xx[s]):
                    for key, j in choices(opts, m).items():
                        selections.append([s, g + 1, key, ids(g)[j]])
            table("lock.csv", "seed generation method id", selections)
            print(
                "frozen",
                hashlib.sha256(
                    model.read_bytes() + (folder / "lock.csv").read_bytes()
                ).hexdigest(),
                flush=True,
            )
            if "lock" in sys.argv:
                return
        for s in streams:
            scores[s] = play(s, phase, panels[phase])[:, 0]
            print(phase, s, "audited", flush=True)
        if phase == "fit":
            fitted = freeze(
                [xx[s] for s in streams], [25 * scores[s].sum(axis=2) for s in streams]
            )
            write(model, (json.dumps(fitted, indent=1) + "\n").encode())
    arms = []
    for s in seeds:
        points = scores[s]
        mean = 25 * points.sum(axis=2).mean(axis=1)
        for g, opts in enumerate(xx[s]):
            indices = ids(g)
            for idx, vec in zip(indices, opts, strict=True):
                arms.append([s, g + 1, idx, *vec[:-1], mean[idx]])
            sel = {k: indices[j] for k, j in choices(opts, m).items()}
            sel.update(
                oracle=indices[int(mean[indices].argmax())],
                history=int(mean[: 3 * g + 4].argmax()),
            )
            for k, i in sel.items():
                parent = points[indices[0]]
                change = points[i] - parent
                menu.append(
                    [
                        s,
                        g + 1,
                        k,
                        i,
                        mean[i],
                        np.maximum(0, change).sum() / 2,
                        np.maximum(0, -change).sum() / 2,
                    ]
                )
    table(
        "options.csv",
        "seed generation id terms kl older strong weak uct10 points",
        arms,
    )
    table("choices.csv", "seed generation method id points gained lost", menu)
    summary = []
    for g in range(4):
        for method in [
            "parent",
            "default",
            "loss",
            "diverse",
            "learned",
            "oracle",
            "history",
        ]:
            by_seed = []
            for s in seeds[3:]:
                (i,) = [
                    i
                    for h, k, name, i, *_ in menu
                    if h == s and k == g + 1 and name == method
                ]
                by_seed.append(25 * scores[s][i].sum(axis=1))
            z = np.array(by_seed)
            base = np.array([25 * scores[s][3 * g + 1].sum(axis=1) for s in seeds[3:]])
            summary.append(
                [
                    g + 1,
                    method,
                    *interval(z.mean(axis=0).tolist()),
                    *interval((z - base).mean(axis=0).tolist()),
                    *z.mean(axis=1),
                ]
            )
    table(
        "summary.csv",
        "generation method pct lo hi change low high seed104 seed105 seed106",
        summary,
    )


if __name__ == "__main__":
    run()
