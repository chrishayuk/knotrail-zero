"""Fresh whole games and an exact both-controls replication. Only read frozen arms."""

from shared_v import work, res, store, digest, interval, table
from functional import (
    positions,
    initial,
    apply,
    replay,
    check,
    options,
    searches,
    sym,
    state,
)
from external import position, generate, raw, value
from course_end import exact
from fast import export, call
from catalog import setup
from lessons import rows
from replicate_fit import lessons
from statistics import NormalDist
import copy
import random
import subprocess
import numpy as np
import json
import gzip
import sys

arms = ["stalled", "atomic", "library", "no_new_dependencies", "mute_gates"]


def models(k):
    setup(k)
    fits = {}
    for h, src in enumerate(["plateau", "induced"]):
        base = json.loads((res / f"{src}-{k}.json").read_text())
        existing = {t[0] for t in base["stalled"]}
        for label in arms:
            terms = copy.deepcopy(base.get(label, base["library"]))
            if label in arms[3:]:
                for t in terms:
                    if t[4] and (label == "mute_gates" or t[4] not in existing):
                        t[-1] = 0
            fits[f"{h}-{label}"] = terms
    export(k, fits, "replicate", [(67, key) for key in fits])


def seen():
    result = set()
    for stream in [
        *(rows(k) for k in range(6)),
        *(lessons(k) for k in range(3)),
        *(gzip.open(res / f"more-{k}.gz", "rt") for k in range(3)),
    ]:
        for line in stream:
            a, b = map(int, line.split()[2:4])
            if (a | b).bit_count() in (20, 28, 58):
                result.add(sym(a, b))
    return result


def starts(filename="replica-starts.txt", blocks=4, first=958171, second=959108):
    f = res / filename
    if f.exists():
        return [bytes.fromhex(p) for p in f.read_text().splitlines()]
    blocked = seen()
    for p in [res / "larger.txt", res / "openings.txt", *res.glob("*-starts.txt")]:
        for s in p.read_text().splitlines():
            blocked.add(sym(*state(replay(8, bytes.fromhex(s))[0], 1)))
    assert len(positions(ladder=True, wide=True, plateau=True)) == 1024
    out = []
    for block in range(blocks):
        rng = random.Random(first + block)
        active = [(initial(8), []) for _ in range(332)]
        for t in range(16 + 8 * (block % 2)):
            side = (-1) ** t
            active = [(b, p) for b, p in active if options(b, side)]
            queries = [
                (*state(b, side), second + block * 350 + i, t, 30)
                for i, (b, p) in enumerate(active)
            ]
            answers = searches(queries) if block % 2 and t >= 6 else {}
            for (b, p), q in zip(active, queries, strict=True):
                mv = answers.get(q, rng.choice(options(b, side)))
                apply(b, side, mv)
                p.append(mv)
        for b, p in active:
            q = sym(*state(b, 1))
            if q not in blocked and options(b, 1):
                blocked.add(q)
                out.append(bytes(p))
            if len(out) == 256 * (block + 1):
                break
        assert len(out) == 256 * (block + 1)
    store(f.name, "".join(p.hex() + "\n" for p in out))
    return out


def endgames(n=4096, seed=960800, f="replica-proofs.gz"):
    if not (res / f).exists():
        blocked = seen()
        if f != "replica-proofs.gz":
            for row in gzip.open(res / "replica-proofs.gz", "rt"):
                blocked.add(sym(*position(row.split()[0])))
        for src in [
            "course-end",
            "solved-random",
            "solved-shift",
            *(
                p.stem
                for a in ("random", "shift")
                for p in res.glob(f"single-{a}-*.gz")
            ),
        ]:
            for row in gzip.open(res / f"{src}.gz", "rt"):
                blocked.add(sym(*position(row.split()[0])))
        data = []
        for j in (0, 1):
            for a, b, p in generate(seed + j, n + 128, bool(j)):
                key = sym(a, b)
                if key in blocked:
                    continue
                blocked.add(key)
                data.append((a, b, p))
                if len(data) == n * (j + 1):
                    break
            assert len(data) == n * (j + 1)
        results = (
            value.archive.call("inspect", raw([r[:2] for r in data]))
            .decode()
            .splitlines()
        )
        store(
            f,
            gzip.compress(
                "".join(
                    f"{r[2]} {x}\n" for r, x in zip(data, results, strict=True)
                ).encode(),
                mtime=0,
            ),
        )
    return [
        (position(s), exact(ans))
        for s, ans in (r.split(" ", 1) for r in gzip.open(res / f, "rt"))
    ]


def play(k, paths):
    out = []
    for j in range(16):
        f = f"replica-games-{k}-{j}.gz"
        if not (res / f).exists():
            assert "play" in sys.argv
            req = [
                (*state(replay(8, paths[i])[0], 1), seat, 962020 + 2 * i + seat, 100)
                for i in range(j * 64, j * 64 + 64)
                for seat in (0, 1)
            ]
            v = call(k, "match", req, "replicate")
            store(f, gzip.compress(("\n".join(v) + "\n").encode(), mtime=0))
        for t, line in zip(range(128), gzip.open(res / f, "rt"), strict=True):
            p = paths[64 * j + t // 2]
            scores = {q: check(p.hex() + q, t % 2, None) / 2 for q in set(line.split())}
            out.append([scores[q] for q in line.split()])
        print("seats", k, j, flush=True)
    return np.array(out).reshape(1024, 2, 2, len(arms)).mean(1)


def solve(k, data):
    f = f"replica-end-{k}.gz"
    if not (res / f).exists():
        assert "solve" in sys.argv
        out = subprocess.check_output(
            [work / "player/verify", str(k), "replicate"],
            input="".join(f"{a} {b}\n" for (a, b), _ in data).encode(),
        )
        store(f, gzip.compress(out, mtime=0))
    wins = []
    for line, (_, ref) in zip(gzip.open(res / f, "rt"), data, strict=True):
        oracle, m = line.split("|")
        assert exact(oracle) == ref
        wins.append([int(t) == 1 for t in m.split()[1::2]])
    print("proof", k, flush=True)
    return np.array(wins, dtype=int).reshape(8192, 2, len(arms))


def summarize(name, a):
    rows = []
    for k in range(2):
        for i, label in enumerate(arms):
            for j, ref in enumerate(arms):
                u = a[:, :, k, i]
                v = a[:, :, k, j]
                d = (u - v).mean(0)
                margin = (
                    NormalDist().inv_cdf(1 - 0.025 / 2)
                    * np.std(d, ddof=1)
                    / np.sqrt(len(d))
                )
                rows.append(
                    [
                        k,
                        label,
                        ref,
                        len(d),
                        (u > v).sum(),
                        (u < v).sum(),
                        *interval(u.mean(0)),
                        *interval(d),
                        d.mean() - margin,
                        d.mean() + margin,
                        *(u - v).mean(1),
                    ]
                )
    table(
        f"replica-{name}.csv",
        "group arm ref roots gains losses score low high delta lower upper lo975 hi975 h0 h1 h2",
        rows,
    )


if __name__ == "__main__":
    for key, h in json.loads((res / "induced-lock.json").read_text()).items():
        assert digest(res / key) == h
    if "export" in sys.argv:
        for k in range(3):
            models(k)
    if "solve" in sys.argv:
        panel = endgames()
        summarize("proof", np.stack([solve(k, panel) for k in range(3)]))
    if "play" in sys.argv:
        paths = starts()
        summarize("games", np.stack([play(k, paths) for k in range(3)]))
