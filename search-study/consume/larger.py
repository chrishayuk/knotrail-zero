"""Fresh post-pilot assessment. Keep the controls and the score weights fixed."""

from matches import (
    openings,
    exclude,
    sym,
    state,
    replay,
    initial,
    options,
    apply,
    searches,
    rows,
    check,
    sealed,
    engine,
)
from shared_v import store, interval, table, res
from fast import names, call, export
import random
import gzip
import json
import sys
import numpy as np

labels = [
    "ordinary",
    "repeat",
    "review",
    "witness",
    "promote",
    "sham",
    "drop305",
    "swap",
    "disable",
    "ordinary24",
    "repeat24",
    "review24",
    "witness24",
    "promote24",
    "sham24",
    "review8",
    "promote8",
]


def setup(k):
    data = json.loads((res / f"learning-{k}.json").read_text())
    layout = []
    for label in labels:
        key = label.rstrip("248")
        cut = int(label[len(key) :] or 0)
        src = {"drop305": "review", "swap": "review", "disable": "promote"}.get(
            key, key
        )
        data[label] = data[src][: cut or None]
        assert len(data[label]) >= cut
        layout.append((names.index(key), label))
    export(k, data, "later", layout)


def starts():
    f = res / "larger.txt"
    if f.exists():
        return [bytes.fromhex(p) for p in f.read_text().splitlines()]
    seen = exclude()
    for p in openings():
        seen.add(sym(*state(replay(8, p)[0], 1)))
    for k in range(6):
        for row in rows(k):
            a, b = map(int, row.split()[2:4])
            if (a | b).bit_count() in (20, 28):
                seen.add(sym(a, b))
    result = []
    for j in range(4):
        rng = random.Random(788010 + j)
        paths = [(initial(8), []) for _ in range(335)]
        for t in range(16 + 8 * (j % 2)):
            side = (-1) ** t
            paths = [(b, p) for b, p in paths if options(b, side)]
            q = [
                (*state(b, side), 788100 + j * 400 + i, t, 30)
                for i, (b, _) in enumerate(paths)
            ]
            moves = searches(q) if j % 2 and t >= 6 else {}
            for (b, p), key in zip(paths, q, strict=True):
                a = moves.get(key, rng.choice(options(b, side)))
                p.append(a)
                apply(b, side, a)
        for b, p in paths:
            key = sym(*state(b, 1))
            if key in seen or not options(b, 1):
                continue
            seen.add(key)
            result.append(bytes(p))
            if len(result) == (j + 1) * 256:
                break
        assert len(result) == (j + 1) * 256
    store(f.name, "".join(p.hex() + "\n" for p in result))
    return result


def draw(paths, k):
    setup(k)
    scores = []
    requests = {}
    for start in range(0, 512, 32):
        f = f"later-{k}-{start // 32}.gz"
        queries = [
            (
                *state(replay(8, paths[i])[0], 1),
                seat,
                790200 + k // 3 * 1024 + i * 2 + seat,
                100,
            )
            for i in range(start, start + 32)
            for seat in (0, 1)
        ]
        if not (res / f).exists():
            assert "play" in sys.argv
            batch = call(k, "match", queries, "later")
            assert len(batch) == 64
            store(f, gzip.compress(("\n".join(batch) + "\n").encode(), mtime=0))
        for offset, line in enumerate(gzip.open(res / f, "rt")):
            p = paths[start + offset // 2]
            z = {
                seq: check(p.hex() + seq, offset % 2, None) / 2
                for seq in set(line.split())
            }
            scores.append([z[seq] for seq in line.split()])
            if offset < 2:
                b = replay(8, p)[0]
                for t, m in enumerate(bytes.fromhex(line.split()[2])):
                    s = (-1) ** t
                    if t % 2 != offset % 2:
                        requests[
                            (*state(b, s), queries[offset][3], t, 100, 0, 64, 0)
                        ] = m
                    if m < 64:
                        apply(b, s, m)
        print("verified", f, flush=True)
    assert [t[0] for t in engine(list(requests))] == list(requests.values())
    return np.array(scores).reshape(512, 2, len(labels)).mean(1), len(requests)


if __name__ == "__main__":
    sealed()
    paths = starts()
    report = []
    for cohort in range(2):
        count = 0
        data = []
        for k in range(cohort * 3, cohort * 3 + 3):
            scores, n = draw(paths[cohort * 512 : (cohort + 1) * 512], k)
            data.append(scores)
            count += n
        for key, sl in [
            ("all", slice(None)),
            ("random", slice(256)),
            ("uct", slice(256, None)),
        ]:
            a = np.array(data)[:, sl]
            for j, offset in enumerate(labels):
                for h, r in enumerate(labels):
                    x = a[:, :, j]
                    y = a[:, :, h]
                    report.append(
                        [
                            cohort,
                            key,
                            offset,
                            r,
                            x.shape[1],
                            *x.mean(1),
                            *interval(x.mean(0)),
                            *interval((x - y).mean(0)),
                            int((x > y).sum()),
                            int((x < y).sum()),
                            count,
                        ]
                    )
        table(
            f"larger-{cohort}.csv",
            "sample family arm ref starts h0 h1 h2 score low high delta lower upper better worse uct_checked",
            report,
        )
        report = []
