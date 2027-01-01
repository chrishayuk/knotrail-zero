"""Fresh test of a single learned chain, chosen before opening this panel."""

from matches import (
    sym,
    check,
    rows,
    options,
    state,
    apply,
    replay,
    initial,
    searches,
    sealed,
)
from shared_v import res, store, interval, table, work, load, prev
from fast import export, call
from external import position, generate, raw, value
from larger import starts
import numpy as np
import random
import subprocess
import copy
import gzip
import json
import sys


def setup():
    sealed()
    terms = json.loads((res / "learning-1.json").read_text())["promote"]
    mute = copy.deepcopy(terms)
    plain = copy.deepcopy(terms)
    j = next(i for i, t in enumerate(terms) if t[0] == 1044)
    assert terms[j][4] == 1024
    mute[j][1:3] = [0, 1]
    plain[j][3:5] = [-1, 0]
    export(
        1,
        {"full": terms, "mute": mute, "plain": plain},
        "single",
        [(5, n) for n in ("full", "mute", "plain")],
    )


def exam():
    exclude = set()
    for k in range(6):
        for row in rows(k):
            a, b = map(int, row.split()[2:4])
            if (a | b).bit_count() == 58:
                exclude.add(sym(a, b))
    for tag in ("random", "shift"):
        for row in gzip.open(res / f"solved-{tag}.gz", "rt"):
            exclude.add(sym(*position(row.split()[0])))
    for tag in ("fresh", "shift"):
        for row in gzip.open(prev / (tag + ".gz"), "rt"):
            exclude.add(sym(*position(row.split()[0])))
    for tag in ("758453", "758454"):
        for record in load(prev / f"stress-{tag}.gz"):
            exclude.add(sym(*position(record[0])))
    report = []
    grouped = {}
    for index, tag in enumerate(("random", "shift")):
        out = []
        for j in range(16):
            f = f"single-{tag}-{j}.gz"
            if not (res / f).exists():
                assert "run" in sys.argv
                fresh = []
                for a, b, p in generate(806901 + index * 16 + j, 1100, index == 1):
                    if sym(a, b) not in exclude:
                        fresh.append((a, b, p))
                    if len(fresh) == 1024:
                        break
                assert len(fresh) == 1024
                xy = [r[:2] for r in fresh]
                oracle = value.archive.call("inspect", raw(xy)).decode().splitlines()
                payload = "".join(f"{a} {b}\n" for a, b in xy)
                z = subprocess.check_output(
                    [work / "player/verify", "1", "single"], input=payload, text=True
                ).splitlines()
                records = []
                for path, line, answer in zip(fresh, z, oracle, strict=True):
                    score, pred = line.split("|")
                    sm = list(map(int, score.split()))
                    ov = list(map(int, answer.split()))
                    assert dict(zip(sm[::2], sm[1::2])) == dict(zip(ov[::2], ov[1::2]))
                    records.append(path[-1] + " " + line + "\n")
                store(f, gzip.compress("".join(records).encode(), mtime=0))
            for line in gzip.open(res / f, "rt"):
                p, rest = line.split(" ", 1)
                key = sym(*position(p))
                assert key not in exclude
                exclude.add(key)
                scores, pred = rest.split("|")
                sm = list(map(int, scores.split()))
                y = dict(zip(sm[::2], sm[1::2]))
                v = list(map(int, pred.split()))
                out.append(
                    [
                        [m, int(y[m] == max(y.values())), int(z == 1), y[m], z]
                        for m, z in zip(v[::2], v[1::2])
                    ]
                )
            print("node", tag, j, flush=True)
        data = np.array(out)
        assert data.shape == (16384, 3, 5)
        for arm, ref in [(0, 1), (0, 2), (2, 1)]:
            a, b = data[:, arm], data[:, ref]
            d = a[:, 2] - b[:, 2]
            grouped.setdefault((arm, ref), []).append(d)
            report.append(
                [
                    tag,
                    arm,
                    ref,
                    len(a),
                    int((a[:, 0] != b[:, 0]).sum()),
                    int((a[:, 3] > b[:, 3]).sum()),
                    int((a[:, 3] < b[:, 3]).sum()),
                    int(a[:, 2].sum()),
                    int(b[:, 2].sum()),
                    int((d > 0).sum()),
                    int((d < 0).sum()),
                    *interval(d),
                ]
            )
    table(
        "single.csv",
        "panel arm ref roots changed improved worsened guaranteed baseline gained lost delta lower upper",
        report,
    )
    pooled = []
    for (a, b), d in grouped.items():
        mid = np.mean(d)
        rad = 1.96 * np.sqrt(sum(v.var(ddof=1) / len(v) for v in d)) / 2
        pooled.append([a, b, mid, mid - rad, mid + rad])
    table("single-estimate.csv", "arm ref delta low high", pooled)


def openings():
    f = res / "single-starts.txt"
    if f.exists():
        return [bytes.fromhex(x) for x in f.read_text().splitlines()]
    from matches import exclude

    seen = exclude()
    for p in [
        *starts(),
        *(
            bytes.fromhex(s)
            for p in ["openings", "strong-starts"]
            for s in (res / f"{p}.txt").read_text().splitlines()
        ),
    ]:
        seen.add(sym(*state(replay(8, p)[0], 1)))
    for k in range(6):
        for row in rows(k):
            a, b = map(int, row.split()[2:4])
            if (a | b).bit_count() in (20, 28):
                seen.add(sym(a, b))
    allpaths = []
    for j in range(8):
        rng = random.Random(808816 + j)
        active = [(initial(8), []) for _ in range(340)]
        for t in range(16 + 8 * (j % 2)):
            s = (-1) ** t
            active = [(b, p) for b, p in active if options(b, s)]
            req = [
                (*state(b, s), 809001 + j * 350 + i, t, 30)
                for i, (b, p) in enumerate(active)
            ]
            uct = searches(req) if j % 2 and t >= 6 else {}
            for (b, p), q in zip(active, req, strict=True):
                m = uct.get(q, rng.choice(options(b, s)))
                apply(b, s, m)
                p.append(m)
        for b, p in active:
            key = sym(*state(b, 1))
            if key in seen or not options(b, 1):
                continue
            seen.add(key)
            allpaths.append(bytes(p))
            if len(allpaths) == 256 * (j + 1):
                break
        assert len(allpaths) == 256 * (j + 1)
    store(f.name, "".join(p.hex() + "\n" for p in allpaths))
    return allpaths


def games():
    p = openings()
    outcomes = []
    games = []
    for j in range(32):
        f = f"single-play-{j}.gz"
        if not (res / f).exists():
            assert "run" in sys.argv
            req = [
                (*state(replay(8, p[i])[0], 1), s, 821403 + i * 2 + s, 100)
                for i in range(j * 64, j * 64 + 64)
                for s in range(2)
            ]
            z = call(1, "match", req, "single")
            store(f, gzip.compress(("\n".join(z) + "\n").encode(), mtime=0))
        for i, line in enumerate(gzip.open(res / f, "rt")):
            seq = line.split()
            games.append(seq)
            outcomes.append(
                [check(p[j * 64 + i // 2].hex() + s, i % 2, None) / 2 for s in seq]
            )
        print("games", j, flush=True)
    outcomes = np.array(outcomes).reshape(2048, 2, 3)
    seq = np.array(games).reshape(outcomes.shape)
    report = []
    for tag, ix in [
        ("random", np.arange(2048) // 256 % 2 == 0),
        ("uct", np.arange(2048) // 256 % 2 == 1),
        ("all", np.ones(2048, bool)),
    ]:
        a = outcomes[ix].mean(1)
        for i, r in [(0, 1), (0, 2), (2, 1)]:
            d = a[:, i] - a[:, r]
            report.append(
                [
                    tag,
                    i,
                    r,
                    len(d),
                    int((seq[ix, :, i] != seq[ix, :, r]).sum()),
                    a[:, i].mean(),
                    a[:, r].mean(),
                    *interval(d),
                ]
            )
    table(
        "single-games.csv",
        "panel arm ref openings different score baseline delta low high",
        report,
    )


if __name__ == "__main__":
    setup()
    if "games" in sys.argv:
        games()
    else:
        exam()
