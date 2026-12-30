"""Lossless Othello stream partition. No assessment outcomes used in learning."""

from pathlib import Path
import hashlib
import sys
import json
import gzip
import struct
from functools import lru_cache

p = Path("search-study/vi")
out = p / "results"
w = Path("work/vi")
old = p.parent / "consume"
sys.path.insert(0, str(old))
from train import pack, section  # noqa: E402


def sha(b):
    return hashlib.sha256(b).hexdigest()


def freeze(f, raw):
    if isinstance(raw, str):
        raw = raw.encode()
    if f.exists():
        assert f.read_bytes() == raw, f
    else:
        temp = f.with_suffix(f.suffix + ".pending")
        temp.write_bytes(raw)
        temp.replace(f)


def put(f, d):
    data = json.dumps(d, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    freeze(f, gzip.compress(data, mtime=0) if f.suffix == ".gz" else data)


def read(f):
    return json.loads(
        gzip.decompress(f.read_bytes()) if f.suffix == ".gz" else f.read_bytes()
    )


def perm(i, t):
    r, c = divmod(i, 8)
    if t & 1:
        r, c = c, r
    return (7 - r if t & 2 else r) * 8 + (7 - c if t & 4 else c)


def table(t):
    return [
        [
            sum(1 << perm(i * 8 + j, t) for j in range(8) if n >> j & 1)
            for n in range(256)
        ]
        for i in range(8)
    ]


tables = [table(t) for t in range(8)]


@lru_cache(4096)
def forms(a):
    x = a.to_bytes(8, "little")
    return tuple(sum(r[n] for r, n in zip(t, x)) for t in tables)


def key(a, b):
    return min(zip(forms(a), forms(b)))


def split():
    used = set()
    for stage, offset, limit, group in [
        ("past", 0, 36, "donor"),
        ("past", 36, 48, "hold"),
        ("later", 0, 32, "learn"),
        ("later", 32, 48, "qualify"),
        ("later", 48, 64, "sealed"),
    ]:
        for k in range(12):
            lines = gzip.decompress((out / f"{stage}-{k}.gz").read_bytes()).splitlines()
            keep = []
            for row in lines:
                g, _, a, b, *mv = map(int, row.split())
                if not offset <= g < limit or len(mv) < 4:
                    continue
                canonical = key(a, b)
                if canonical in used:
                    continue
                used.add(canonical)
                keep.append(row)
            assert set(int(row.split()[0]) for row in keep) == set(range(offset, limit))
            (w / f"{group}-{k}.txt").write_bytes(b"\n".join(keep) + b"\n")
            print(group, k, len(keep), flush=True)
    with (w / "avoid").open("w") as f:
        for a, b in sorted(used):
            print(a, b, file=f)


def records(k, group):
    return (w / f"{group}-{k}.txt").read_bytes().splitlines()


def table_raw(k):
    return bytes(
        b % 256
        for t in read(old / "results/catalogs.json")[f"{k % 3}-chain-512"]
        for b in t
    )


def feature_data(k, donor, n):
    discovery = records(k, "donor" if donor else "learn")
    discovery = [r for r in discovery if int(r.split()[0]) < n]
    private = records(k, "hold" if donor else "qualify")
    raw = pack(k + (not donor), discovery + private)
    metadata = dict(
        teaching=n,
        examples=len(discovery),
        private=len(private),
        private_games=12 if donor else 16,
        actions=sum((len(r.split()) - 4) // 2 for r in discovery),
    )
    return raw + section(struct.pack("<I", len(discovery))) + section(
        struct.pack("<I", 61040001 + k)
    ) + section(table_raw(k + int(not donor))), metadata


def snapshot(k, mode, n):
    return out / f"run-{k}-{mode}-{n}.json.gz"


def evidence(k, mode, n):
    raw, meta = feature_data(k, mode == "source", n)
    directory = history = weights = b""
    if mode != "source":
        d = read(snapshot(k, "source", 36))
        terms = d[-1]["terms"]
        if mode in ("P", "C", "optim", "random"):
            directory = bytes(x for r in terms for x in r[1:3])
        if mode in ("D", "ungated", "safe"):
            history = bytes(x for step in d[1:] for r in step["offer"] for x in r[:2])
        if mode in ("B", "C", "D", "ungated", "safe", "optim"):
            weights = b"".join(
                struct.pack("<4i", r[1], r[2], r[3], r[5]) for r in terms
            )
    payload = raw + section(directory) + section(history) + section(weights)
    return payload, dict(
        meta, priorities=len(directory), trace=len(history), weights=len(weights)
    )


if __name__ == "__main__":
    split()
