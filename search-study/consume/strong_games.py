"""Prospective strong-parent evaluation. Search is restricted to the opponent."""

from matches import (
    initial,
    replay,
    sym,
    apply,
    state,
    options,
    exclude,
    searches,
    engine,
    check,
)
from larger import starts
from strength import decide, setup
from shared_v import res, interval, table, store, digest
from fast import names
from lessons import rows
import gzip
import random
import json
import sys
import numpy as np

champ = names[:7] + ["disable"]


def panel():
    for filename, pin in json.loads((res / "strong-lock.json").read_text()).items():
        assert digest(res / filename) == pin
    f = res / "strong-starts.txt"
    if f.exists():
        return [bytes.fromhex(s) for s in f.read_text().splitlines()]
    seen = exclude()
    for path in starts():
        seen.add(sym(*state(replay(8, path)[0], 1)))
    for f2 in (res / "openings.txt",):
        for seed in f2.read_text().splitlines():
            seen.add(sym(*state(replay(8, bytes.fromhex(seed))[0], 1)))
    for record in [
        *(gzip.open(res / f"more-{k}.gz", "rt") for k in range(3)),
        *(rows(k) for k in range(6)),
    ]:
        for line in record:
            a, b = map(int, line.split()[2:4])
            if (a | b).bit_count() in (20, 28):
                seen.add(sym(a, b))
    roots = []
    for j in range(2):
        rng = random.Random(805611 + j)
        active = [(initial(8), []) for _ in range(158)]
        for t in range(16 + j * 8):
            s = (-1) ** t
            active = [(b, p) for b, p in active if options(b, s)]
            queries = [
                (*state(b, s), 805631 + j * 200 + i, t, 30)
                for i, (b, p) in enumerate(active)
            ]
            uct = searches(queries) if j and t >= 6 else {}
            for (b, p), q in zip(active, queries, strict=True):
                a = uct.get(q, rng.choice(options(b, s)))
                apply(b, s, a)
                p.append(a)
        for b, p in active:
            key = sym(*state(b, 1))
            if key in seen or not options(b, 1):
                continue
            seen.add(key)
            roots.append(bytes(p))
            if len(roots) == (j + 1) * 128:
                break
        assert len(roots) == (j + 1) * 128
    store(f.name, "".join(p.hex() + "\n" for p in roots))
    return roots


def games(paths, k, block, roster=champ, evaluator=decide, columns=names, seed=806100):
    active = {
        (i, a, seat): (replay(8, path)[0], path)
        for i, path in enumerate(paths)
        if i // 32 == block
        for seat in (0, 1)
        for a in roster
    }
    rows = []
    for t in range(128):
        if not active:
            break
        s = (-1) ** t
        cpu, own, actions = {}, {}, {}
        for key, (b, path) in active.items():
            i, arm, seat = key
            if not options(b, s):
                if not options(b, -s):
                    z = check(path.hex(), seat, None)
                    rows.append(f"{i} {k} {arm} {seat} {z} {path.hex()}\n")
                else:
                    actions[key] = 64
            elif t % 2 == seat:
                own[key] = state(b, s)
            else:
                cpu[key] = (*state(b, s), seed + i * 2 + seat, t, 100, 0, 64, 0)
        if own:
            ix = {x: j for j, x in enumerate(dict.fromkeys(own.values()))}
            moves = evaluator(k, list(ix))
            actions.update(
                {
                    key: int(moves[ix[x], columns.index(key[1])])
                    for key, x in own.items()
                }
            )
        inputs = list(dict.fromkeys(cpu.values()))
        outs = dict(zip(inputs, engine(inputs), strict=True))
        actions.update({key: outs[x][0] for key, x in cpu.items()})
        nxt = {}
        for key, m in actions.items():
            b, path = active[key]
            if m < 64:
                apply(b, s, m)
            nxt[key] = b, path + bytes([m])
        active = nxt
    assert not active
    return gzip.compress("".join(sorted(rows)).encode(), mtime=0)


def run():
    paths = panel()
    results = np.full((3, len(champ), 256, 2), -1.0)
    paths_changed = np.zeros_like(results)
    for k in range(3):
        setup(k)
        for j in range(8):
            f = f"strong-play-{k}-{j}.gz"
            if not (res / f).exists():
                assert "play" in sys.argv
                store(f, games(paths, k, j))
            records = {}
            for row in gzip.open(res / f, "rt"):
                i, h, a, s, z, path = row.split()
                i, h, s, z = map(int, [i, h, s, z])
                assert (
                    i // 32 == j
                    and h == k
                    and path.startswith(paths[i].hex())
                    and check(path, s, None) == z
                )
                results[k, champ.index(a), i, s] = z / 2
                records[(i, s, a)] = path
            for (i, s, a), p in records.items():
                paths_changed[k, champ.index(a), i, s] = int(
                    records[(i, s, "parent")] != p
                )
            print("strong", f, flush=True)
    assert (results >= 0).all()
    report = []
    for label, sl in [
        ("all", slice(None)),
        ("random", slice(128)),
        ("uct", slice(128, None)),
    ]:
        x = results[:, :, sl].mean(-1)
        for j, a in enumerate(champ):
            for r, ref in enumerate(champ):
                d = x[:, j] - x[:, r]
                report.append(
                    [
                        label,
                        a,
                        ref,
                        d.shape[1],
                        int(paths_changed[:, j, sl].sum()),
                        *x[:, j].mean(1),
                        *interval(x[:, j].mean(0)),
                        *interval(d.mean(0)),
                    ]
                )
    table(
        "strong-play.csv",
        "panel arm ref openings changed_vs_value h0 h1 h2 score low high delta lower upper",
        report,
    )


if __name__ == "__main__":
    run()
