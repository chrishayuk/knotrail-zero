"""Post-freeze qualification. No calls from training. No feedback to acquisition."""

from data import w, out, put, read, records, snapshot, key, old
from run import ARMS
from freeze import lock
import random
import numpy as np
import sys
import subprocess
import tempfile
import resource
import time

sys.path.insert(0, "search-study/othello-replay")
from panel import apply, options, start


def state(b, c):
    return tuple(
        sum(1 << j for j, v in enumerate(b) if v == s) for s in [c, "BW"[c == "B"]]
    )


def samples(exam, n, seed, seen):
    rng = random.Random(seed)
    data = []
    while len(data) < n:
        b = start()
        path = []
        odd = len(data) % 2
        depth = 54 if exam else 16 + 8 * odd
        for t in range(122):
            side = "BW"[t % 2]
            moves = options(b, side)
            if b.count(".") == 60 - depth:
                a, d = state(b, side)
                canonical = key(a, d)
                if len(moves) >= 2 and canonical not in seen and (exam or t == depth):
                    data.append([bytes(path).hex(), a, d])
                    seen.add(canonical)
                break
            if not moves:
                if not options(b, "BW"[1 - t % 2]):
                    break
                m = 64
            else:
                edge = [i for i in moves if i % 8 in (0, 7) or i // 8 in (0, 7)]
                m = rng.choice(
                    edge if exam and odd and edge and rng.random() < 0.65 else moves
                )
            apply(b, side, m)
            path.append(m)
    return data


def pops():
    seen = {tuple(map(int, r.split())) for r in (w / "avoid").read_text().splitlines()}
    put(out / "end.json.gz", samples(True, 1024, 61010001, seen))
    put(out / "opening.json.gz", samples(False, 128, 61020001, seen))


def variants(k):
    d = {}
    for m in ARMS:
        for i, x in enumerate(read(snapshot(k, m, 32))):
            d[f"{m}.{i}"] = x["terms"]
    for n in (4, 12):
        for m in "A P B C D S".split():
            d[f"{m}@{n}"] = read(snapshot(k, m, n))[-1]["terms"]
    for arm in ["D", "safe"]:
        for mode in ["all", "later"]:
            terms = [t[:] for t in d[arm + ".10"]]
            for t in terms:
                if t[3] >= 0 and (mode == "all" or t[4] >= 1200):
                    t[5] = 0
            d[arm + "-" + mode] = terms
    return d


def write_panel(k, items, path):
    terms = read(old / "results/catalogs.json")[f"{k % 3}-chain-512"]
    text = [str(k % 3)] + [" ".join(map(str, r)) for r in terms]
    for model in items.values():
        text.append(str(len(model)))
        for i, (node, a, b, g, parent, weight) in enumerate(model):
            assert (g == -1 and not parent) or 0 <= g < i and model[g][0] == parent
            text.append(f"{a} {b} {g} {weight}")
    path.write_text("\n".join(text) + "\n")


def batch(k, items, cmd, rows, base=None):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    t = time.monotonic()
    payload = ("".join(" ".join(map(str, row)) + "\n" for row in rows)).encode()
    with tempfile.TemporaryDirectory(dir=w) as f:
        path = w.__class__(f) / "panel"
        write_panel(k + 1 if base is None else base, items, path)
        result = subprocess.run(
            [w / "exam", cmd, path], input=payload, capture_output=True, check=True
        )
    cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
    return result.stdout.decode().splitlines(), [
        round(cpu.ru_utime + cpu.ru_stime - before.ru_utime - before.ru_stime, 6),
        round(time.monotonic() - t, 6),
        int(result.stderr.split()[-1]),
    ]


def scores(k, items, lines, base=None):
    rows = [list(map(int, r.split())) for r in lines]
    data, usage = batch(k, items, "scores", [(r[2], r[3]) for r in rows], base)
    raw = [list(map(int, r.split())) for r in data]
    mats = [np.array(r[1:], dtype=np.int32).reshape(-1, len(items)) for r in raw]
    masks = [r[0] for r in raw]
    return rows, mats, masks, usage


def predict(k, items, dest=out, data=None):
    rows, mats, _, cost = scores(
        k, items, records(k, "sealed") if data is None else data
    )
    traj = []
    for row, z in zip(rows, mats, strict=True):
        y = np.array(row[5::2])
        assert len(y) == len(z)
        choice = z.argmax(axis=0)
        prob = y / y.sum()
        logits = z * 1e-6
        loss = np.log(np.exp(logits).sum(axis=0)) - (logits * prob[:, None]).sum(axis=0)
        traj.append(
            [
                row[0],
                y[choice].tolist(),
                (loss * 1e7).round().astype(int).tolist(),
                np.array(row[4::2])[choice].tolist(),
            ]
        )
    put(dest / f"pred-{k}.gz", dict(names=list(items), rows=traj))
    return cost


def prove(k, items, dest=out):
    rows = read(dest / "end.json.gz")
    raw, cost = batch(k, items, "prove", [(a, b) for _, a, b in rows])
    assert len(raw) == len(rows)
    data = []
    for line in raw:
        left, right = line.split("|")
        action = list(map(int, left.split()))
        truth = dict(zip(action[::2], action[1::2]))
        result = list(map(int, right.split()))
        assert len(result) == 2 * len(items)
        assert all(z <= truth[m] for m, z in zip(result[::2], result[1::2]))
        data.append([action, result])
    put(dest / f"proof-{k}.gz", dict(names=list(items), rows=data))
    return cost


def play(k, items, dest=out, rows=None, keys=None, offset=61030001):
    if rows is None:
        rows = read(out / "opening.json.gz")
    if keys is None:
        keys = (
            ["A.0", "B.0"]
            + [f"{m}.10" for m in ARMS]
            + ["A.2", "P.2", "S.2", "D-all", "D-later"]
        )
    panel = {m: items[m] for m in keys}
    raw, cost = batch(
        k,
        panel,
        "match",
        [
            (a, b, s, offset + 2 * i + s)
            for i, (_, a, b) in enumerate(rows)
            for s in (0, 1)
        ],
    )
    assert len(raw) == len(rows) * 2 and all(
        len(row.split()) == len(panel) for row in raw
    )
    put(dest / f"games-{k}.gz", dict(names=keys, rows=[r.split() for r in raw]))
    return cost


if __name__ == "__main__":
    lock()
    if "pops" in sys.argv:
        pops()
    for k in range(12):
        models = variants(k)
        for name, method in [("pred", predict), ("proof", prove), ("games", play)]:
            if name not in sys.argv:
                continue
            f = w / f"{name}-{k}.cost"
            if f.exists():
                continue
            cost = method(k, models)
            put(f, cost)
            print(k, name, cost, flush=True)
