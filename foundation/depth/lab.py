"""Both games share scoring, native policy loading and sampling controls."""

import sys, subprocess, ctypes as ct
from pathlib import Path
from functools import lru_cache
from random import Random

sys.path.insert(0, "foundation/novel")
import game as o
import acquire
from game import read, save, digest, sign
from consumer import item, reopen, use

here = Path("foundation/depth")
out = here / "results"
out.mkdir(exist_ok=True)
work = Path("work/depth")
g = sys.argv[1] if len(sys.argv) > 1 else "o"
assert g in ("o", "c")
disc = g == "o"
levels = [2, 4, 6, 8, 10, 12, 16] + ([32, 60] if disc else [42])
initial = o.initial if disc else (0, 0)


def empty(s):
    return (64 if disc else 42) - (s[0] | s[1]).bit_count()


def key(s):
    if disc:
        return o.sym(s)
    return min(
        s,
        tuple(
            sum(
                ((b >> (8 * y + j)) & 1) << (8 * y + 6 - j)
                for j in range(7)
                for y in range(6)
            )
            for b in s
        ),
    )


u = ct.c_uint64
f = ct.c_double
lib = ct.CDLL(str(work / f"{g}.lib"))
for fn, extra, ret in [
    (lib.legal_mask, [], u),
    (lib.direct, [ct.c_size_t], ct.c_uint8),
    (lib.after, [ct.c_uint8], u),
    (lib.observe, [ct.c_uint8, ct.POINTER(ct.c_int32)], None),
    (lib.pick_mask, [ct.POINTER(f), ct.c_size_t], ct.c_uint8),
]:
    fn.argtypes = [u, u, *extra]
    fn.restype = ret


@lru_cache(150000)
def moves(s):
    v = lib.legal_mask(*s)
    if not v:
        return (64,) if disc and lib.legal_mask(*s[::-1]) else ()
    r = []
    while v:
        r.append((v & -v).bit_length() - 1)
        v &= v - 1
    return tuple(r)


def play(s, m):
    if m == 64:
        return s[::-1]
    x = lib.after(*s, m)
    return (s[1] & ~x, x)


def margin(s):
    return o.diff(s) if disc else (-1 if lib.finished(*s) else 0)


if not disc:
    lib.finished.argtypes = [u, u]
    lib.finished.restype = ct.c_uint8


def replay(p):
    s = initial
    for m in bytes.fromhex(p):
        assert m in moves(s)
        s = play(s, m)
    return s


@lru_cache(180000)
def base(s, k=1):
    ms = moves(s)
    return ms[0] if len(ms) == 1 else lib.direct(*s, k)


@lru_cache(10000)
def obs(s):
    a, b = base(s), base(s, 0)
    rows = []
    for m in moves(s):
        z = (ct.c_int32 * 26)()
        lib.observe(*s, m, z)
        rows.append((*z, int(a == m), int(b == m)))
    return rows


if not disc:
    # Bind the previous within-root regression to C4 observations in this process only.
    acquire.obs, acquire.moves = obs, moves
specs = [None]
pointers = [None]
ids = {digest(None): 0}


def register(rule):
    k = digest(rule)
    if k not in ids:
        ids[k] = len(specs)
        specs.append(rule)
        pointers.append((f * (3 * len(rule)))(*(n for t in rule for n in t)))
    return ids[k]


def encode(chain):
    return tuple(
        [0]
        + [
            register(chain[j]) if j < len(chain) else 0
            for j, l in enumerate(levels)
            for _ in range(l - (levels[j - 1] if j else 0))
        ]
    )


@lru_cache(90000)
def score(s, i):
    if not i:
        return base(s)
    ptr = pointers[i]
    return lib.pick_mask(*s, ptr, len(ptr))


def pick(s, chain):
    return score(s, chain[empty(s)])


def write_native(file, chain):
    file.write_text(
        "".join(
            f"{h} {len(t or [])} "
            + " ".join(str(x) for term in (t or []) for x in term)
            + "\n"
            for h, t in zip(levels, chain)
        )
    )


def sample(rng, n, seen, fit=False):
    for _ in range(3000):
        s = initial
        p = []
        for i in range(n):
            opts = moves(s)
            if not opts or opts == (64,):
                break
            if not disc:
                opts = [a for a in opts if moves(play(s, a))]
            if not opts:
                break
            m = rng.choice(opts)
            p.append(m)
            s = play(s, m)
        if len(p) != n or len(moves(s)) < 1 + int(fit):
            continue
        k = key(s)
        if k in seen:
            continue
        seen.add(k)
        return bytes(p).hex()
    raise RuntimeError((g, n, fit))


def prior():
    seen = set()

    def add(p):
        seen.add(key(replay(p)))

    if disc:
        from roots import excluded

        seen = excluded()
        for h in range(12):
            for rows in read(o.out / f"roots{h}.gz"):
                for p in rows:
                    add(p)
        for name in ["exam", "confirm"]:
            for panel in read(o.out / f"{name}.json"):
                for rows in panel.values():
                    for p in rows:
                        add(p)
        for j in range(2):
            for r in read(o.out / f"parents{j}.gz"):
                add(r["path"])
    else:
        prev = Path("foundation/invent/results")
        for typ, n in [("c", 6), ("r", 12)]:
            for h in range(n):
                for rows in read(prev / f"{typ}{h}.gz")["batches"]:
                    for row in rows:
                        add(row["path"])
        for j in range(12):
            for tag in ["rep", "c-play"]:
                for row in read(prev / f"{tag}{j:02}.gz"):
                    add(row["root"])
    return seen
