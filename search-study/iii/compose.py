"""Small decisions over static relations. No solver or external opponent input."""

from pathlib import Path
import io
import csv
import json
import sys
import numpy as np

lab = Path("work/iii")
out = Path("search-study/iii/records/compose")
out.mkdir(exist_ok=True, parents=True)
bins = np.loadtxt(lab / "bins.txt", dtype=int).tolist()


def save(name, s):
    p = out / name
    if p.exists():
        assert p.read_text() == s, name
    else:
        p.write_text(s)


def table(name, head, rows):
    stream = io.StringIO()
    w = csv.writer(stream, lineterminator="\n")
    w.writerow(head.split())
    w.writerows(rows)
    save(name, stream.getvalue())


def data(name):
    blob = np.fromfile(lab / f"{name}.features", np.uint8).reshape(
        -1, 15 + len(bins) * 6 * 7
    )
    n = blob[:, 0]
    order = blob[:, 1:8]
    y = blob[:, 8:15]
    assert (np.sort(order, axis=1) == np.arange(7)).all()
    legal = ((1 << order) * (np.arange(7) < n[:, None])).sum(axis=1, dtype="uint8")
    assert np.all(legal)
    features = blob[:, 15:].reshape(len(blob), len(bins) * 6, 7)
    return n, order, y, legal, features


def row_values(order, y):
    # Lookup of first eligible action in every nonempty restriction.
    k = np.arange(len(order))
    chosen = np.zeros((128, len(order)), np.uint8)
    for j in reversed(range(7)):
        a = order[:, j]
        chosen = np.where((np.arange(128, dtype="uint8")[:, None] >> a) & 1, a, chosen)
    return y[k, chosen].astype(np.int8), chosen


def all_masks(f):
    for t in range(1, 7):
        yield np.packbits(f >= t, axis=-1, bitorder="little")[:, :, 0].T


def make(f):
    return np.concatenate(list(all_masks(f)))


def literal(i):
    b = i % len(bins * 6)
    return [*bins[b // 6], b % 6, i // len(bins * 6) + 1]


def apply(masks, program, legal):
    now = legal.copy()
    for a, op, b in program:
        m = masks[a]
        if op == 1:
            m = m & masks[b]
        if op == 2:
            m = m | masks[b]
        tmp = now & m
        now = np.where(tmp != 0, tmp, now)
    return now


def score(matrix, base, values):
    v = (
        values[np.where(matrix > 0, matrix, base), np.arange(len(base))]
        - values[base, np.arange(len(base))]
    )
    good = v.clip(min=0).sum(axis=1)
    bad = (-v).clip(min=0).sum(axis=1)
    return good, bad


def fit(name):
    n, o, y, e, f = data(name)
    # Only positions that can distinguish two eligible actions inform the fit.
    mask = np.arange(7) < n[:, None]
    ordered = np.take_along_axis(y, o, axis=1)
    useful = np.any((ordered != ordered[:, 0, None]) & mask, axis=1)
    f = f[useful]
    e = e[useful]
    values, _ = row_values(o[useful], y[useful])
    pos = make(f)
    masks = np.concatenate([pos, pos ^ 127])
    print(name, len(y), len(e), masks.shape, flush=True)
    indices = np.arange(len(masks))
    kinds = indices % 6
    plans = {}
    log = []
    for kind, range_, penalty, mix in [
        ("counts", indices[kinds == 0], 1, False),
        ("retained", indices[kinds < 2], 1, False),
        ("lift", indices, 1, False),
        ("unsigned", indices, 0, True),
        ("signed", indices, 1, True),
        ("conservative", indices, 4, True),
    ]:
        program = []
        for step in range(5):
            base = apply(masks, program, e)
            matrix = base & masks[range_]
            good, bad = score(matrix, base, values)
            net = good - penalty * bad
            ix = int(np.argmax(net))
            best = (net[ix], good[ix], bad[ix], int(range_[ix]), 0, 0)
            if mix:
                shortlist = []
                fingerprints = set()
                for r in np.argsort(-net, kind="stable"):
                    key = matrix[r].tobytes()
                    if key in fingerprints or not good[r]:
                        continue
                    shortlist.append(int(range_[r]))
                    fingerprints.add(key)
                    if len(shortlist) >= 12:
                        break
                for a in shortlist:
                    for op in [1, 2]:
                        other = (
                            (matrix & masks[a])
                            if op == 1
                            else (matrix | (base & masks[a]))
                        )
                        g, b = score(other, base, values)
                        gain = g - penalty * b
                        j = int(np.argmax(gain))
                        if gain[j] > best[0]:
                            best = (gain[j], g[j], b[j], a, op, int(range_[j]))
            netgain, g, b, a, op, c = best
            if netgain <= 0:
                break
            program.append([a, op, c])
            log.append([name, kind, len(program), len(e), g, b, a, op, c])
        plans[kind] = program
    return plans, log


def train():
    all_plans = {}
    rows = []
    for h in "abc":
        all_plans[h], log = fit(h)
        rows.extend(log)
    save("fit.json", json.dumps(all_plans, indent=2) + "\n")
    table("growth.csv", "history kind step discriminating better worse a op b", rows)
    total = 6 * len(bins) * 6
    table(
        "library.csv",
        "id us them open op threshold invert",
        [[i, *literal(i % total), int(i >= total)] for i in range(2 * total)],
    )


def test(h, plans, stage):
    n, o, y, e, f = data(stage)
    mat = make(f)
    mat = np.concatenate([mat, mat ^ 127])
    vals, chosen = row_values(o, y)
    j = np.arange(len(o))
    initial = vals[e, j]
    actual = chosen[e, j]
    optimum = y.max(axis=1)
    seq = (lab / f"{stage}.features.in").read_text().splitlines()
    ply = np.array(list(map(len, seq)))
    assert len(seq) == len(o)
    for name, p in plans.items():
        prev = initial
        for step in range(len(p) + 1):
            now = apply(mat, p[:step], e)
            v = vals[now, j]
            move = chosen[now, j]
            for band, u in [
                ("all", np.ones(len(y), bool)),
                ("middle", (ply >= 12) & (ply <= 25)),
            ]:
                yield [
                    stage,
                    h,
                    name,
                    step,
                    band,
                    int(sum(u)),
                    int(sum((initial == optimum) & u)),
                    int(sum((v == optimum) & u)),
                    int(sum((move != actual) & u)),
                    int(sum((v > initial) & u)),
                    int(sum((v < initial) & u)),
                    int(sum((v > prev) & u)),
                    int(sum((v < prev) & u)),
                    int((v - initial)[u].sum()),
                ]
            prev = v


def evaluate(stage):
    plans = json.loads((out / "fit.json").read_text())
    rows = [r for h, p in plans.items() for r in test(h, p, stage)]
    table(
        stage + ".csv",
        "stage h method step band n entry optimal changed raised lowered step_raised step_lowered net",
        rows,
    )


if __name__ == "__main__":
    for step in sys.argv[1:]:
        if step == "fit":
            train()
        else:
            evaluate(step)
