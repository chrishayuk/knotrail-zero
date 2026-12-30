"""Fresh Othello paired games. No search or labels on the Zero side."""

from common_acq import save, table, out
from observe import twin, inputs
from program import pick, evaluate
from compare import check, interval, sym
from games import initial, replay
from rounds import options, apply, state, exclude, searches
from rivals import Edax
from record import value
from ocup import engine
from holdout import eligible, graph_score
from native import parse
from functools import lru_cache
import numpy as np
import random
import sys
import json
import gzip

variants = ["graph-promote", "graph-choices", "graph-reuse", "graph-safe"]
arms = ["direct", "first", "promote", "flat", *variants]


def starts():
    if (out / "openings.txt").exists():
        return [
            bytes.fromhex(r) for r in (out / "openings.txt").read_text().splitlines()
        ]
    seen = exclude()
    for p in [
        twin.out / "ot-starts.txt",
        value.out / "starts.txt",
        value.previous.out / "starts.txt",
        value.archive.out / "starts.txt",
        value.archive.here / "excluded.txt",
        *(value.archive.prior.out / f"{a}.txt" for a in ["openings", "repeat"]),
    ]:
        for row in p.read_text().splitlines():
            seen.add(sym(*state(replay(8, bytes.fromhex(row))[0], 1)))
    for k in range(3):
        for row in gzip.open(out / f"lessons-{k}.gz", "rt"):
            p = bytes.fromhex(row.split()[0])
            if len(p) >= 16:
                seen.add(sym(*state(*replay(8, bytes_to_path(p[:16])))))
            if len(p) >= 24:
                seen.add(sym(*state(*replay(8, bytes_to_path(p[:24])))))
    roots = []
    for f in (0, 1):
        rng = random.Random(748209 + f)
        active = [(initial(8), []) for _ in range(72)]
        for t in range(16 + f * 8):
            s = (-1) ** t
            active = [(b, p) for b, p in active if options(b, s)]
            req = [(*state(b, s), 749010 + i, t, 30) for i, (b, p) in enumerate(active)]
            z = searches(req) if f and t >= 6 else {}
            for (b, p), q in zip(active, req, strict=True):
                a = z.get(q, rng.choice(options(b, s)))
                apply(b, s, a)
                p.append(a)
        rows = []
        for b, p in active:
            key = sym(*state(b, 1))
            if key not in seen and options(b, 1):
                seen.add(key)
                rows.append(bytes(p))
        assert len(rows) >= 32
        roots.append(rows[:32])
    records = [r for pair in zip(*roots) for r in pair]
    save("openings.txt", "".join(r.hex() + "\n" for r in records))
    return records


def bytes_to_path(p):
    return [-1 if a == 64 else a for a in p]


@lru_cache(None)
def read(k, phase, arm):
    if arm in variants:
        return parse((out / f"native-{k}-{arm[6:]}.txt").read_text())[-1]
    if arm == "direct":
        return None
    name = "promote" if arm == "first" else arm
    return json.loads((out / f"0-{k}-{phase}-{name}.json").read_text())["bank"][
        0 if arm == "first" else -1
    ]


def decide(k, boards):
    b = inputs(boards, k)
    left = np.array([64 - (x | y).bit_count() for x, y in boards])
    y = {}
    for arm in arms:
        scores = evaluate(b, None).copy()
        if arm in variants:
            ix = (left == 6)[b["r"]]
            if ix.any():
                scores[ix] = graph_score(b, read(k, "six", arm))[ix]
        elif arm != "direct":
            for tag, mask in [("six", left == 6), ("early", (left > 6) & (left <= 48))]:
                if mask.any():
                    ix = mask[b["r"]]
                    scores[ix] = evaluate(b, read(k, tag, arm))[ix]
        y[arm] = b["m"][pick(b["r"], scores)]
    return y


def games(roots, block, k):
    edax = Edax(1)
    live = {
        (i, a, opp, s): (replay(8, path)[0], path)
        for i, path in enumerate(roots)
        if i // 16 == block
        for a in arms
        for opp in ("uct", "edax")
        for s in range(2)
    }
    rows = []
    for t in range(96):
        if not live:
            break
        move = {}
        external = {}
        search = {}
        own = {}
        side = (-1) ** t
        for key, (b, path) in live.items():
            i, a, opp, seat = key
            if not options(b, side):
                if not options(b, -side):
                    z = check(path.hex(), seat, None)
                    rows.append(f"{i} {k} {a} {opp} {seat} {z} {path.hex()}\n")
                else:
                    move[key] = 64
            elif t % 2 == seat:
                own[key] = state(b, side)
            elif opp == "edax":
                if path not in external:
                    external[path] = edax.choose(path)
                move[key] = external[path]
            else:
                search[key] = (*state(b, side), 750010 + 2 * i + seat, t, 100, 0, 64, 0)
        if own:
            idx = {p: j for j, p in enumerate(dict.fromkeys(own.values()))}
            pred = decide(k, list(idx))
            for key, p in own.items():
                move[key] = int(pred[key[1]][idx[p]])
        unique = list(dict.fromkeys(search.values()))
        z = dict(zip(unique, engine(unique), strict=True))
        for key, p in search.items():
            move[key] = z[p][0]
        nxt = {}
        for key, a in move.items():
            b, path = live[key]
            if a < 64:
                apply(b, side, a)
            nxt[key] = b, path + bytes([a])
        live = nxt
    edax.close()
    assert len(rows) == 64 * len(arms)
    return gzip.compress("".join(sorted(rows)).encode(), mtime=0)


if __name__ == "__main__":
    eligible()
    roots = starts()
    scores = np.full((2, len(arms), 3, 64, 2), -1.0)
    for block in range(4):
        for k in range(3):
            name = f"cup-{block}-{k}.gz"
            if not (out / name).exists():
                assert "run" in sys.argv
                save(name, games(roots, block, k))
            for r in gzip.open(out / name, "rt"):
                i, h, arm, opp, s, z, path = r.split()
                i, h, s, z = map(int, [i, h, s, z])
                assert i // 16 == block and h == k
                assert path.startswith(roots[i].hex()) and check(path, s, None) == z
                scores[int(opp == "edax"), arms.index(arm), h, i, s] = z / 2
            print("verified", name, flush=True)
    assert (scores >= 0).all()
    rows = []
    for opp, data in zip(["uct100", "edax1"], scores.mean(4)):
        for a, x in zip(arms, data):
            for ref in ["direct", "first", "flat", "graph-choices"]:
                rows.append(
                    [
                        opp,
                        a,
                        ref,
                        *x.mean(1),
                        *interval(x.mean(0).tolist()),
                        *interval((x - data[arms.index(ref)]).mean(0).tolist()),
                    ]
                )
    table("cup.csv", "opponent arm ref h0 h1 h2 score low high delta lower upper", rows)
