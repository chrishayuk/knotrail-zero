from pathlib import Path
import sys, os, gzip, json, hashlib, subprocess, functools, statistics
from contextlib import contextmanager

sys.path[:0] = ["foundation/gap", "foundation/direct"]
from trial import *
from results4 import ci

T = Path("foundation/teachers")
H = Path("work/teachers")
O = T / "results"


def check():
    if (H / "STOP").exists():
        raise InterruptedError("stopped between blocks")


def write(p, x):
    if p.exists():
        assert read(p) == x, p
        return
    data = json.dumps(x, sort_keys=True, separators=(",", ":")).encode()
    f = p.with_suffix(".part")
    f.write_bytes(gzip.compress(data, mtime=0) if p.suffix == ".gz" else data)
    f.replace(p)


def fresh(n, seed, earlier=()):
    pool = read(R / "dev.gz") + list(earlier)
    for root, names in [(R, ["hold", "native", "scale"]), (Z2, ["hold", "screen"])]:
        for k in names:
            pool += read(root / (k + ".gz"))["roots"]
    return starts(n, seed, pool)


@contextmanager
def pipe(cmd):
    p = subprocess.Popen(cmd, text=True, stdin=-1, stdout=-1)

    def call(s):
        print(s, file=p.stdin, flush=True)
        v = p.stdout.readline().split()
        assert v, s
        return v

    try:
        yield call
    finally:
        p.stdin.close()
        assert p.wait() == 0


def arg(z):
    return max((3, 2, 4, 1, 5, 0, 6), key=z.__getitem__)
