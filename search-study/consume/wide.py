"""Give the strong parent all moves. Consult the graph proposal without inference search."""

from shared_v import res, prev, work, store, table, digest, interval
from functional import positions
from strength import Address, pairs, from_batch, model, payload, policy
from fast import export, call as predict
from train import parameters, section, call
from rebuild import evidence
from restart import terms
from catalog import setup
from strong_games import games, check
from pathlib import Path
from collections import Counter
import sys
import struct
import tempfile
import gzip
import numpy as np
import json

branches = ["ordinary", "repeat", "review", "learned-chain"]
labels = ["parent", *branches, "pair-repeat", "pair-review"]
layout = list(zip([0, 1, 2, 3, 67, 2, 3], labels, strict=True))


def score(k, xy):
    b = Address(k, xy)
    ab = pairs(b)
    q = from_batch(b)
    cfg = model("mixed", k)
    vote = payload(q, cfg, 0) > cfg["packs"][0]["cut"]
    v = b.base.copy()
    v[ab[vote]] = v[ab[vote, ::-1]]
    z = np.rint(v * 1e6).astype(np.int64)
    idx = ab[np.arange(len(xy)), vote.astype(int)]
    gap = np.maximum(
        1, np.rint(np.abs(b.base[ab[:, 0]] - b.base[ab[:, 1]]) * 1e6).astype(int)
    )
    z[idx] = np.maximum(z[idx], z[ab[np.arange(len(xy)), 1 - vote.astype(int)]] + 1)
    assert np.abs(z).max() < 100000000
    return [
        (
            b.moves[s],
            z[s],
            ab[i] - s.start if not vote[i] else ab[i, ::-1] - s.start,
            gap[i],
        )
        for i, s in enumerate(b.slices())
    ]


def pack(xy, rows):
    a, b = np.array(xy, dtype="<u8").T
    return b"".join(
        map(
            section,
            [
                a.tobytes(),
                b.tobytes(),
                bytes(int(m) for mv, *_ in rows for m in mv),
                bytes(len(s[0]) for s in rows),
                np.concatenate([s[1] for s in rows]).astype("<i4").tobytes(),
            ],
        )
    )


def prepare(k):
    cases = sorted(
        [
            list(map(int, r.split()))
            for r in gzip.open(res / f"more-{k}.gz", "rt")
            if len(r.split()) >= 8
        ],
        key=lambda r: r[0],
    )
    xy = [tuple(r[2:4]) for r in cases]
    rows = []
    for j in range(0, len(xy), 256):
        rows.extend(score(k, xy[j : j + 256]))
    counts = []
    for r, (m, z, p, gap) in zip(cases, rows, strict=True):
        votes = dict(zip(r[4::2], r[5::2], strict=True))
        assert set(m) == set(votes) and len(m) == len(votes) and np.argmax(z) == p[0]
        counts.extend(votes[a] for a in m)
    data = (
        pack(xy, rows)
        + section(np.array(counts, "<i4").tobytes())
        + section(parameters())
        + section(struct.pack("<I", sum(r[0] < 192 for r in cases)))
    )
    return data, xy[::59]


def install(k):
    setup(k)
    models = json.loads((res / f"wide-{k}.json").read_text())
    two = json.loads((res / f"strong-{k}.json").read_text())
    for n in ["repeat", "review"]:
        models["pair-" + n] = two[n]
    export(k, models, "wide", layout)


def fit(k):
    if (res / f"wide-score-{k}.txt").exists():
        return
    data, valid = prepare(k)
    with tempfile.TemporaryDirectory(dir=work) as d:
        src, db, dst = [Path(d) / s for s in ["source", "state", "test"]]
        db.write_bytes(
            gzip.decompress((prev / f"review-{k}-chain.sqlite.gz").read_bytes())
        )
        src.write_bytes(data)
        call("use-init", db, src)
        src.write_bytes(evidence(k))
        survey = call("use-survey", db, src)
        src.unlink()
        before = (res / f"survey-{k}.txt").read_text()
        assert [s for s in before.splitlines() if s.startswith("row ")] == [
            s for s in survey.splitlines() if s.startswith("row ")
        ]
        store(f"wide-survey-{k}.txt", survey)
        trace = []
        models = {}
        for branch in branches:
            trace.append(call("use-step", db, branch, 6))
            models[branch] = terms(db, branch)
            print(k, branch, len(models[branch]), flush=True)
        store(f"wide-{k}.json", json.dumps(models, sort_keys=True) + "\n")
        store(f"wide-{k}.txt", "".join(trace))
        install(k)
        rows = score(k, valid)
        src.write_bytes(pack(valid, rows))
        m, v = decide(k, valid, True)
        assert np.array_equal(m[:, 0], policy(valid, k)[0])
        tally = 0
        for j, name in enumerate(branches):
            call("use-test", db, name, src, dst, "induced")
            scored = np.concatenate([vals[j + 1] for vals in v])
            assert np.array_equal(np.fromfile(dst, "<i4", len(scored)), scored)
            tally += len(scored)
        store(f"wide-score-{k}.txt", f"{k} {len(valid)} {tally}\n")


events = Counter()


def decide(k, xy, save=False):
    rows = score(k, xy)
    moves = []
    scores = []
    for row, line in zip(rows, predict(k, "details", xy, "wide"), strict=True):
        m, z, ab, gap = row
        raw = (
            np.array(list(map(int, line.split())), dtype=object)
            .reshape(len(labels), -1)[:, 1:]
            .astype(np.int64)
        )
        assert len(m) == raw.shape[1] and (np.diff(m) > 0).all()
        change = raw - raw[:1]
        scores.append(change + z)
        picks = (change + z).argmax(1)
        picks[-2:] = ab[(change[-2:, ab] + np.array([gap, 0])).argmax(1)]
        assert picks[0] == ab[0]
        moves.append(m[picks])
        if not save:
            events["queries"] += 1
            for name, p in zip(labels, picks, strict=True):
                events[name] += int(p not in ab)
    out = np.stack(moves)
    return (out, scores) if save else out


def play():
    for f, h in json.loads((res / "wide-lock.json").read_text()).items():
        assert digest(res / f) == h
    paths = positions(ladder=True, wide=True)
    z = np.full((3, 512, 2, len(labels)), -1.0)
    for k in range(3):
        install(k)
        for j in range(16):
            f = f"wide-{k}-{j}.gz"
            c = f"wide-{k}-{j}.json"
            if not (res / f).exists():
                assert "play" in sys.argv
                events.clear()
                data = games(paths, k, j, labels, decide, labels, 905000)
                store(c, json.dumps(events, sort_keys=True) + "\n")
                store(f, data)
            for row in gzip.open(res / f, "rt"):
                i, h, a, s, y, path = row.split()
                i, h, s, y = map(int, [i, h, s, y])
                assert (
                    h == k
                    and i // 32 == j
                    and path.startswith(paths[i].hex())
                    and check(path, s, None) == y
                )
                ix = k, i, s, labels.index(a)
                assert z[ix] < 0
                z[ix] = y / 2
            print("wide", k, j, flush=True)
    assert (z >= 0).all()
    data = z.mean(2)
    out = []
    for panel, sl in [
        ("all", slice(None)),
        ("random", slice(256)),
        ("uct", slice(256, None)),
    ]:
        a = data[:, sl]
        for i, arm in enumerate(labels):
            for j, ref in enumerate(labels):
                u = a[:, :, i]
                v = a[:, :, j]
                out.append(
                    [
                        panel,
                        arm,
                        ref,
                        u.shape[1],
                        *interval(u.mean(0)),
                        *interval((u - v).mean(0)),
                        *(u - v).mean(1),
                    ]
                )
    table(
        "wide.csv",
        "panel arm ref starts score low high delta lower upper h0 h1 h2",
        out,
    )


if __name__ == "__main__":
    if "fit" in sys.argv:
        for k in range(3):
            fit(k)
        store(
            "wide-lock.json",
            json.dumps(
                {
                    p.name: digest(p)
                    for k in range(3)
                    for p in [
                        res / f"wide-{k}.json",
                        res / f"wide-{k}.txt",
                        res / f"wide-score-{k}.txt",
                        res / f"wide-survey-{k}.txt",
                        res / f"strong-{k}.json",
                    ]
                },
                sort_keys=True,
            )
            + "\n",
        )
    else:
        play()
