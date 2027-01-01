"""Paired qualification. Do not access from fitting."""

from journal import binary, out, prev, use, lines, save, table
from score import Batch, names
from common import old_panels, read
from games import initial, replay
from transfer import bit
from compare import sym, interval, check, options, flipped, roots, seeds
from qualify import panels
from base import util
from pathlib import Path
import gzip
import sys
import random
import numpy as np


def state(b, s):
    a = bit(p for p in b if b[p] == s)
    return a, bit(b) ^ a


def apply(b, s, m):
    assert m in options(b, s)
    b.update(dict.fromkeys([m, *flipped(b, s, m)], s))


def searches(req):
    payload = "".join(" ".join(map(str, x)) + "\n" for x in req).encode()
    return (
        dict(zip(req, map(int, binary("engine", 0, payload).split()), strict=True))
        if req
        else {}
    )


def exclude():
    known = set()

    def add(a, b):
        if (a | b).bit_count() in (20, 28):
            known.add(sym(a, b))

    for p in [
        *Path("search-study/iii/records/transfer/s1024").glob("*.exposures"),
        *(util.iv / f"results/{s}/roots.txt" for s in seeds),
        *(util.iv / f"results/channels/{i}.roots" for i in range(3)),
        *util.out.glob("impact-*.roots"),
    ]:
        for r in p.read_text().splitlines():
            add(*map(int, r.split()))
    for batch in [
        *roots(True).values(),
        *panels().values(),
        old_panels(),
        old_panels(True),
        *[
            dict(
                x.split() for x in (prev / f"results/{f}.txt").read_text().splitlines()
            )
            for f in ["starts", "fresh"]
        ],
    ]:
        for path in batch.values():
            add(*state(replay(8, bytes.fromhex(path))[0], 1))
    for k in range(3):
        for file in [
            prev / f"results/teach-{k}.gz",
            use / f"results/train-{k}.gz",
            out / f"experience-{k}.gz",
        ]:
            for r in read(file):
                add(*map(int, r.split()[2:4]))
    return known


def generate(replication=False):
    starts = []
    known = exclude()
    size = 256 if replication else 192
    if replication:
        for path in (out / "openings.txt").read_text().splitlines():
            known.add(sym(*state(replay(8, bytes.fromhex(path))[0], 1)))
    for family in (0, 1):
        rng = random.Random(679301 + family + 500 * replication)
        batch = {i: (initial(8), []) for i in range(size + 68)}
        for t in range(24 if family else 16):
            side = (-1) ** t
            req = {
                i: (*state(b, side), 50000 + i + 1000 * replication, t, 30)
                for i, (b, path) in batch.items()
                if options(b, side)
            }
            ans = searches(list(req.values())) if family and t >= 6 else {}
            batch = {i: batch[i] for i in req}
            for i, (b, path) in batch.items():
                m = ans[req[i]] if ans else rng.choice(options(b, side))
                apply(b, side, m)
                path.append(m)
        for b, path in batch.values():
            key = sym(*state(b, 1))
            if key not in known and options(b, 1):
                known.add(key)
                starts.append(bytes(path).hex())
                if len(starts) == size * (family + 1):
                    break
        assert len(starts) == size * (family + 1)
    save(
        "repeat.txt" if replication else "openings.txt",
        "".join(x + "\n" for x in starts),
    )
    return starts


def pick(ms, q, j, seat, t):
    return int(
        random.Random(f"679405/{j}/{seat}/{t}").choice(ms[q == q.max()].tolist())
    )


def panel(k, starts, arms=range(len(names))):
    active = {
        (j, a, seat): (replay(8, bytes.fromhex(path))[0], path)
        for j, path in starts.items()
        for a in arms
        for seat in range(2)
    }
    records = []
    for t in range(96):
        side = (-1) ** t
        live = {}
        ask = {}
        for key, (b, path) in active.items():
            j, a, seat = key
            ops = options(b, side)
            if not ops and not options(b, -side):
                pts = 1 + int(np.sign(sum(b.values()) * (-1) ** seat))
                records.append(f"{j} {a} {seat} {pts} {path}\n")
                continue
            pos = state(b, side)
            if ops:
                if t % 2 == seat:
                    ask[pos] = None
                else:
                    pos = (*pos, 40000 + 2 * j + seat, t, 100)
            live[key] = pos, ops
        if not live:
            break
        replies = searches(
            list(
                dict.fromkeys(
                    pos for pos, ops in live.values() if ops and len(pos) == 5
                )
            )
        )
        if ask:
            data = Batch(k, list(ask))
            scores = data.predictions(k)
            ask = dict(zip(ask, data.slices(), strict=True))
        nxt = {}
        for key, (pos, ops) in live.items():
            j, a, seat = key
            b, path = active[key]
            m = 64
            if ops:
                if t % 2 == seat:
                    ix = ask[pos]
                    assert data.moves[ix].tolist() == sorted(ops)
                    m = pick(data.moves[ix], scores[a, ix], j, seat, t)
                else:
                    m = replies[pos]
                apply(b, side, m)
            nxt[key] = (b, path + f"{m:02x}")
        active = nxt
    assert len(records) == len(starts) * 2 * len(arms)
    return "".join(records).encode()


def main():
    starts = generate()
    scores = np.full((3, 5, len(starts), 2), -1.0)
    for k in range(3):
        for h in range(4):
            file = f"panel-{k}-{h}.gz"
            if not (out / file).exists():
                assert "run" in sys.argv
                save(
                    file,
                    gzip.compress(
                        panel(k, {j: starts[j] for j in range(96 * h, 96 * (h + 1))}),
                        mtime=0,
                    ),
                )
            for r in lines(file):
                *ids, path = r.split()
                j, a, s, z = map(int, ids)
                assert (
                    path.startswith(starts[j])
                    and check(path, s, None) == z
                    and scores[k, a, j, s] < 0
                )
                scores[k, a, j, s] = z / 2
            print(k, h, flush=True)
    assert scores.min() >= 0
    report = []
    for family, span in [
        ("all", slice(None)),
        ("uniform", slice(192)),
        ("uct", slice(192, None)),
    ]:
        pts = scores[:, :, span].mean(3)
        for i, name in enumerate(names):
            v = pts[:, i]
            report.append(
                [
                    family,
                    name,
                    *v.mean(1),
                    *interval(v.mean(0).tolist()),
                    *interval((v - pts[:, 0]).mean(0).tolist()),
                    *interval((v - pts[:, 1]).mean(0).tolist()),
                ]
            )
    table(
        "qualification.csv",
        "family arm h0 h1 h2 score lo hi vs_frozen low high vs_additive lower upper",
        report,
    )


if __name__ == "__main__":
    main()
