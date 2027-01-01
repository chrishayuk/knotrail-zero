"""Legal six-empty starts and rollout observations, without an exact assessor."""

from record import save, read, out
from games import game, replay, capture
from rounds import state
from compare import sym
import random
import subprocess
import gzip
import sys


def generate(seed, n, edge=False):
    rng = random.Random(seed)
    seen = set()
    while len(seen) < n:
        p = game(8, rng, edge)
        if not p:
            continue
        t = len(p)
        for _ in range(2):
            t -= 1
            while p[t] < 0:
                t -= 1
        p = p[:t]
        b, s = replay(8, p)
        assert len(b) == 58
        if sum(bool(capture(b, 8, i, s)) for i in range(64)) < 2:
            continue
        pos = state(b, s)
        key = sym(*pos)
        if key in seen:
            continue
        seen.add(key)
        yield (*pos, bytes(a if a >= 0 else 64 for a in p).hex())


def corpus(tag, seed, n, edge=False):
    f = tag + ".gz"
    if (out / f).exists() and "regen" not in sys.argv:
        return
    data = list(generate(seed, n, edge))
    ask = "".join(f"{x} {y} {seed + 500} {i} 512\n" for i, (x, y, _) in enumerate(data))
    output = subprocess.check_output(
        ["work/inquiry/proxy_check", "engine", "0"], input=ask.encode()
    )
    content = "".join(
        f"{x} {y} {p} {row.strip()}\n"
        for (x, y, p), row in zip(data, output.decode().splitlines(), strict=True)
    )
    save(f, gzip.compress(content.encode(), mtime=0))
    print(tag, n, flush=True)


def unpack(tag):
    pos = []
    visits = []
    for line in read(tag + ".gz"):
        x, y, p, *w = line.split()
        pos.append((int(x), int(y)))
        z = list(map(int, w))
        visits.append(dict(zip(z[::2], z[1::2], strict=True)))
        assert sum(visits[-1].values()) == 511
    return pos, visits


if __name__ == "__main__":
    for k in range(3):
        for i in range(5):
            corpus(f"batch-{k}-{i}", 687200 + 10 * k + i, 2048)
