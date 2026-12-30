"""Use archived Edax engine and the stronger VALUE Direct reference."""

from shared_v import res, store, table, interval
from matches import (
    openings,
    check,
    engine,
    apply,
    options,
    state,
    replay,
    policy,
    sealed,
)
from fast import names, call, export
from rivals import Edax
import numpy as np
import gzip
import sys

panels = ["parent", "ordinary", "repeat", "review", "witness", "promote", "VALUE"]


def games(paths, ids, k):
    edax = Edax(1)
    live = {
        (i, a, opp, s): (replay(8, paths[i])[0], paths[i])
        for i in ids
        for a in panels
        for opp in ("edax", "uct")
        if (opp == "uct" and a == "VALUE") or (opp == "edax" and i % 2 == 0)
        for s in range(2)
    }
    rows = []
    try:
        for t in range(128):
            if not live:
                break
            side = (-1) ** t
            move, external, search, own, ref = {}, {}, {}, {}, {}
            for key, (b, path) in live.items():
                i, a, opp, seat = key
                if not options(b, side):
                    if not options(b, -side):
                        z = check(path.hex(), seat, None)
                        rows.append(f"{i} {k} {a} {opp} {seat} {z} {path.hex()}\n")
                    else:
                        move[key] = 64
                elif t % 2 == seat:
                    (ref if a == "VALUE" else own)[key] = state(b, side)
                elif opp == "edax":
                    if path not in external:
                        external[path] = edax.choose(path)
                    move[key] = external[path]
                else:
                    search[key] = (
                        *state(b, side),
                        787000 + 2 * i + seat,
                        t,
                        100,
                        0,
                        64,
                        0,
                    )
            if own:
                idx = {p: j for j, p in enumerate(dict.fromkeys(own.values()))}
                pred = [
                    list(map(int, line.split())) for line in call(k, "pick", list(idx))
                ]
                for key, p in own.items():
                    move[key] = pred[idx[p]][names.index(key[1])]
            if ref:
                pred = policy(list(ref.values()), k)[0]
                move.update(zip(ref, map(int, pred), strict=True))
            move.update(
                (key, m[0])
                for key, m in zip(search, engine(list(search.values())), strict=True)
            )
            nxt = {}
            for key, a in move.items():
                b, path = live[key]
                if a < 64:
                    apply(b, side, a)
                nxt[key] = b, path + bytes([a])
            live = nxt
        assert not live
    finally:
        edax.close()
    return gzip.compress("".join(sorted(rows)).encode(), mtime=0)


def qualify():
    sealed()
    paths = openings()[:128]
    scores = np.full((2, len(panels), 3, 128, 2), np.nan)
    for k in range(3):
        export(k)
        for j in range(8):
            f = f"extra-{k}-{j}.gz"
            if not (res / f).exists():
                assert "play" in sys.argv
                store(f, games(paths, range(j * 16, j * 16 + 16), k))
            for line in gzip.open(res / f, "rt"):
                i, h, arm, opp, s, z, path = line.split()
                i, h, s, z = map(int, [i, h, s, z])
                assert (
                    i // 16 == j
                    and h == k
                    and path.startswith(paths[i].hex())
                    and check(path, s, None) == z
                )
                scores[int(opp == "edax"), panels.index(arm), k, i, s] = z / 2
            print(f, flush=True)
            for offset, line in enumerate(
                gzip.open(res / f"games-{k}-{j}.gz", "rt"), j * 32
            ):
                for arm in panels[:-1]:
                    path = paths[offset // 2].hex() + line.split()[names.index(arm)]
                    scores[0, panels.index(arm), k, offset // 2, offset % 2] = (
                        check(path, offset % 2, None) / 2
                    )
    rows = []
    for i, op in enumerate(["UCT100", "Edax1"]):
        x = scores[i, :, :, :: 1 + i].mean(-1)
        assert np.isfinite(x).all()
        for arm, d in zip(panels, x):
            for ref in panels:
                rows.append(
                    [
                        op,
                        arm,
                        ref,
                        d.shape[1],
                        *d.mean(1),
                        *interval(d.mean(0)),
                        *interval((d - x[panels.index(ref)]).mean(0)),
                    ]
                )
    table(
        "rivals.csv",
        "opponent arm ref openings h0 h1 h2 mean low high delta lower upper",
        rows,
    )


if __name__ == "__main__":
    qualify()
