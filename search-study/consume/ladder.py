"""Stronger opponents. Full paths and same per-seat opponent stream for all arms."""

from shared_v import work, res, interval, store, table
from functional import resume, positions
from matches import state, check, engine, replay, options, apply
from fast import names, export, call
from strength import setup as stronger, decide
import fcntl
import gzip
import json
import sys
import numpy as np

mapping = [
    (0, "parent"),
    (1, "ordinary"),
    (2, "repeat"),
    (3, "review"),
    (5, "promote"),
    (6, "sham"),
    (61, "site"),
    (63, "chain"),
    (67, "offline"),
    (67, "later"),
]
extra = {
    "VALUE": "parent",
    "V-repeat": "repeat",
    "V-review": "review",
    "V-promote": "promote",
}
roster = [n for _, n in mapping] + list(extra)


def setup(k):
    resume(k)
    stronger(k)
    old = json.loads((res / f"learning-{k}.json").read_text())
    old.update(json.loads((res / f"resumed-{k}.json").read_text()))
    for arm in ("site", "chain"):
        old[arm] = json.loads((res / f"survey-{k}-{arm}.json").read_text())
    export(k, old, "deep", mapping)


def games(paths, k, n, block):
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
        requests, own, known, actions = {}, {}, {}, {}
        for key, (b, path) in active.items():
            i, arm, seat = key
            if not options(b, s):
                if not options(b, -s):
                    z = check(path.hex(), seat, None)
                    rows.append(f"{i} {k} {arm} {seat} {z} {path.hex()}\n")
                else:
                    actions[key] = 64
            elif t % 2 == seat:
                (known if arm in extra else own)[key] = state(b, s)
            else:
                requests[key] = (*state(b, s), 863000 + 2 * i + seat, t, n, 0, 64, 0)
        for is_ref, q in ((False, own), (True, known)):
            if not q:
                continue
            ix = {x: j for j, x in enumerate(dict.fromkeys(q.values()))}
            if is_ref:
                pred = decide(k, list(ix))
                actions.update(
                    {
                        key: int(pred[ix[x], names.index(extra[key[1]])])
                        for key, x in q.items()
                    }
                )
            else:
                pred = [
                    list(map(int, line.split()))
                    for line in call(k, "pick", list(ix), "deep")
                ]
                actions.update(
                    {key: pred[ix[x]][roster.index(key[1])] for key, x in q.items()}
                )
        inputs = list(dict.fromkeys(requests.values()))
        outs = dict(zip(inputs, engine(inputs), strict=True))
        actions.update({key: outs[x][0] for key, x in requests.items()})
        nxt = {}
        for key, m in actions.items():
            b, path = active[key]
            if m < 64:
                apply(b, s, m)
            nxt[key] = b, path + bytes([m])
        active = nxt
    assert not active
    return gzip.compress("".join(sorted(rows)).encode(), mtime=0)


def run(n):
    paths = positions(True)
    data = np.full((3, len(roster), len(paths), 2), -1.0)
    for k in reversed(range(3)) if "reverse" in sys.argv else range(3):
        setup(k)
        for j in reversed(range(16)) if "reverse" in sys.argv else range(16):
            f = f"tough-{n}-{k}-{j}.gz"
            if "reverse" in sys.argv and (res / f).exists():
                return
            if not (res / f).exists():
                assert "play" in sys.argv
                with (work / (f + ".lock")).open("a") as lock:
                    fcntl.flock(lock, fcntl.LOCK_EX)
                    if not (res / f).exists():
                        store(f, games(paths, k, n, j))
            for row in gzip.open(res / f, "rt"):
                i, h, a, s, z, path = row.split()
                i, h, s, z = map(int, [i, h, s, z])
                assert (
                    i // 32 == j
                    and h == k
                    and path.startswith(paths[i].hex())
                    and check(path, s, None) == z
                )
                data[k, roster.index(a), i, s] = z / 2
            print("pilot", n, k, j, flush=True)
    if "reverse" in sys.argv:
        return
    assert (data >= 0).all()
    out = []
    for name, sl in [
        ("all", slice(None)),
        ("random", slice(256)),
        ("uct", slice(256, None)),
    ]:
        a = data[:, :, sl].mean(-1)
        for i, arm in enumerate(roster):
            for j, ref in enumerate(roster):
                d = a[:, i] - a[:, j]
                out.append(
                    [
                        n,
                        name,
                        arm,
                        ref,
                        d.shape[1],
                        *a[:, i].mean(1),
                        *interval(a[:, i].mean(0)),
                        *interval(d.mean(0)),
                    ]
                )
    table(
        f"tough-{n}.csv",
        "budget panel arm ref n h0 h1 h2 score low high delta lower upper",
        out,
    )


if __name__ == "__main__":
    run(int(sys.argv[1]))
