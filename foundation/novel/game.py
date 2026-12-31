"""Othello primitives. This module knows nothing about proof outcomes."""

import ctypes as ct, gzip, hashlib, json
from functools import lru_cache
from pathlib import Path
from random import Random

here = Path("foundation/novel")
out = here / "results"
tmp = Path("work/novel")
out.mkdir(exist_ok=True)


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def save(path, obj):
    data = encode(obj)
    if path.suffix == ".gz":
        data = gzip.compress(data, mtime=0)
    if path.exists():
        assert path.read_bytes() == data, path
    else:
        temp = path.with_suffix(".partial")
        temp.write_bytes(data)
        temp.replace(path)


def read(path):
    return json.loads(
        gzip.decompress(path.read_bytes())
        if path.suffix == ".gz"
        else path.read_bytes()
    )


lib = ct.CDLL(str(tmp / "env.lib"))
u = ct.c_uint64
for fn, extra, ret in [
    (lib.legal_mask, [], u),
    (lib.direct, [ct.c_size_t], ct.c_uint8),
    (lib.after, [ct.c_uint8], u),
    (lib.observe, [ct.c_uint8, ct.POINTER(ct.c_int32)], None),
]:
    fn.argtypes = [u, u, *extra]
    fn.restype = ret
initial = ((1 << 28) | (1 << 35), (1 << 27) | (1 << 36))


@lru_cache(120000)
def moves(s):
    v = lib.legal_mask(*s)
    if not v:
        return (64,) if lib.legal_mask(*s[::-1]) else ()
    L = []
    while v:
        L.append((v & -v).bit_length() - 1)
        v &= v - 1
    return tuple(L)


def play(s, a):
    if a == 64:
        return s[::-1]
    theirs = lib.after(*s, a)
    return (s[1] & ~theirs, theirs)


def replay(p):
    s = initial
    for m in p:
        assert m in moves(s)
        s = play(s, m)
    return s


def empty(s):
    return 64 - (s[0] | s[1]).bit_count()


def diff(s):
    return s[0].bit_count() - s[1].bit_count()


def sign(x):
    return int(x > 0) - int(x < 0)


@lru_cache(160000)
def direct(s, k=1):
    ms = moves(s)
    return ms[0] if len(ms) == 1 else lib.direct(*s, k)


@lru_cache(80000)
def obs(s):
    a, b = direct(s), direct(s, 0)
    features = []
    for m in moves(s):
        assert m < 64
        z = (ct.c_int32 * 26)()
        lib.observe(*s, m, z)
        features.append((*z, int(m == a), int(m == b)))
    return features


def sym(s):
    line = "".join(
        "B" if s[0] >> i & 1 else "W" if s[1] >> i & 1 else "." for i in range(64)
    )
    images = []
    for _ in range(4):
        images.extend([line, "".join(line[i ^ 7] for i in range(64))])
        line = "".join(line[8 * (i % 8) + 7 - i // 8] for i in range(64))
    return min(images)


def sample(rng, n, seen, train=False):
    while True:
        p = []
        s = initial
        for j in range(n):
            ms = moves(s)
            if not ms or ms == (64,):
                break
            a = rng.choice(ms)
            p.append(a)
            s = play(s, a)
        if len(p) != n or not moves(s) or (train and len(moves(s)) < 2):
            continue
        k = sym(s)
        if k in seen:
            continue
        seen.add(k)
        return bytes(p).hex()
