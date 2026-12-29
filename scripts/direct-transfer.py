"""Remove obvious pair conflicts, then examine joint feasibility on held-out self-play."""

from pathlib import Path
import random
import runpy
from itertools import chain
import sys

cap = runpy.run_path("scripts/direct-capacity.py")
distinct = cap["distinct"]
lab = Path("work/zero-iii")
root = Path("results/zero-iii")


def read(seed):
    for r in (lab / f"path-{seed}.txt").read_text().splitlines():
        g, s, _, *rest = r.split()
        board = distinct(s)
        n = sum(len(c) < 6 for c in board)
        yield int(g), s, min(board, board[::-1]), int(rest[n]), n


def study(seed):
    train = {
        b
        for g, s, b, _, _ in chain.from_iterable(read(i) for i in range(301001, 301004))
        if g < 1024
    }
    labels = {}
    for g, s, b, y, n in read(seed):
        if g >= 1024 and b not in train:
            train.add(b)
            if n > 1:
                labels[s] = y
    paths = [None, lab / f"local-{seed}.model", lab / f"wide-{seed}.model"]
    sets = [dict(zip(labels, cap["features"](labels, m), strict=True)) for m in paths]
    order = list(labels)
    random.Random(seed + 301).shuffle(order)
    keep = []
    seen = {}
    for s in order:
        y = labels[s]
        pairs = list(cap["constraints"](sets[0][s], y))
        if any(
            (strict and a == b) or ((b, a) in seen and (strict or seen[b, a]))
            for a, b, strict, _ in pairs
        ):
            continue
        keep.append(s)
        for a, b, strict, _ in pairs:
            seen[a, b] = seen.get((a, b), False) or strict
    assert len(keep) >= 2048
    records = []
    for size in [512, 768, 1024]:
        for j in range(2):
            sample = keep[1024 * j : 1024 * j + size]
            flags = []
            for width, features in zip([480, 576, 576], sets):
                ans = cap["feasible"](
                    [(s, labels[s], features[s]) for s in sample], width
                )
                flags.append("?" if ans is None else str(int(ans)))
            records.append(
                f"{seed} {len(labels)} {len(keep)} {size} {j} " + " ".join(flags)
            )
            print(records[-1], flush=True)
    (root / f"transfer-{seed}.txt").write_text("\n".join(records) + "\n")


if __name__ == "__main__":
    study(int(sys.argv[1]))
