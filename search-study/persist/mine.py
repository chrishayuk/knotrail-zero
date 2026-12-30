"""Read transitions. Predict what could change by learning observed witness patterns."""

from collections import Counter
from math import gcd
import gzip
import json
import subprocess
import sys
from util import out, save, programs, table
from games import initial, capture
from transfer import bit, colors_of, run, compile_rules, offsets


def direction(a, p):
    y = p // 8 - a // 8
    x = p % 8 - a % 8
    divisor = gcd(y, x)
    return y // divisor, x // divisor


neighbours = [
    [
        i + 8 * dy + dx if 0 <= i // 8 + dy < 8 and 0 <= i % 8 + dx < 8 else -1
        for dy, dx in offsets
    ]
    for i in range(64)
]
labels = ["outside", "empty", "same", "different", "marked-same", "marked-different"]


def categories(b, a, mask):
    return [
        0
        if q < 0
        else 1
        if q not in b
        else 2 + int(b[q] != b[a]) + 2 * ((mask >> q) & 1)
        for q in neighbours[a]
    ]


def codebook(p):
    return (bit(p["base"]), [compile_rules(8, p[key]) for key in ("first", "second")])


def layers(b, book):
    base, rules = book
    seq = run(8, colors_of(b), base, rules)
    return {"plain": 0, "sites": seq[0], "links": seq[-1]}


def observations(seed):
    path = out / f"{seed}.gz"
    if not path.exists():
        assert "run" in sys.argv
        raw = subprocess.check_output(
            ["work/iv/rules", "generate", str(seed), "2048"], text=True
        )
        save(
            path.name,
            gzip.compress(
                "".join(r.split()[-1] + "\n" for r in raw.splitlines()).encode(),
                mtime=0,
            ),
        )
    for line in gzip.decompress(path.read_bytes()).decode().splitlines():
        b = initial(8)
        snapshots = []
        for j in range(0, len(line), 2):
            if j // 2 in [16, 32, 44, 52]:
                snapshots.append((b.copy(), {}))
            pair = line[j : j + 2]
            if pair == "--":
                continue
            p = int(pair, 16)
            side = (-1) ** (j // 2)
            flip = capture(b, 8, p, side)
            assert flip
            b.update(dict.fromkeys(flip + [p], side))
            for previous, events in snapshots:
                for a in flip:
                    if a in previous:
                        events.setdefault(a, p)
        yield snapshots


def model(pool):
    return [[*d, *v] for d, v in sorted(pool.items())]


def fit(k):
    seed = 674501 + k
    book = codebook(programs[k])
    pools = {name: {} for name in ("plain", "sites", "links")}
    count = Counter()
    checkpoints = {}
    for n, obs in enumerate(observations(seed), 1):
        for b, events in obs:
            masks = layers(b, book)
            for a, p in events.items():
                assert p not in b
                d = direction(a, p)
                count[d] += 1
                for arm, mask in masks.items():
                    entry = pools[arm].setdefault(d, [0] * 8)
                    for j, test in enumerate(categories(b, a, mask)):
                        entry[j] |= 1 << test
        if n & (n - 1) == 0:
            checkpoints[n] = {key: model(val) for key, val in pools.items()}
    assert n == 2048
    save(f"learner-{k}.json", json.dumps(checkpoints, separators=(",", ":")) + "\n")
    return [[seed, *d, v] for d, v in sorted(count.items())]


if __name__ == "__main__":
    rows = []
    for i in range(3):
        rows.extend(fit(i))
        print(i, "frozen", flush=True)
    table("directions.csv", "seed dy dx pairs", rows)
