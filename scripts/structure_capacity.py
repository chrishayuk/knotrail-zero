"""Replicate the previous held-out blocks and follow nested vocabularies."""

from structure_pairs import cap, root
from itertools import chain
import random
import sys
import runpy

read = runpy.run_path("scripts/direct-transfer.py")["read"]


def blocks(seed):
    train = {
        b
        for g, _, b, _, _ in chain.from_iterable(read(i) for i in range(301001, 301004))
        if g < 1024
    }
    labels = {}
    for g, s, b, y, n in read(seed):
        if g >= 1024 and b not in train:
            train.add(b)
            if n > 1:
                labels[s] = y
    ordered = list(labels)
    random.Random(seed + 301).shuffle(ordered)
    seen = {}
    keep = []
    for s, v in zip(ordered, cap["features"](ordered), strict=True):
        pairs = list(cap["constraints"](v, labels[s]))
        if any(
            (strict and a == b) or ((b, a) in seen and (strict or seen[b, a]))
            for a, b, strict, _ in pairs
        ):
            continue
        keep.append(s)
        for a, b, strict, _ in pairs:
            seen[a, b] = seen.get((a, b), False) or strict
    prev = cap["root"] / f"transfer-{seed}.txt"
    assert [seed, len(labels), len(keep)] == list(
        map(int, prev.read_text().split()[:3])
    )
    return labels, keep[:2048]


def run(seed):
    labels, lines = blocks(seed)
    widths = [("refit", 480)] + [
        (a, n) for a in ("ordinary", "structural", "recursive") for n in (528, 576)
    ]
    result = []
    cached = {}
    for arm, width in widths:
        if arm not in cached:
            cached[arm] = list(cap["features"](lines, root / f"{arm}-{seed}.model"))
        cases = [
            (s, labels[s], {c: v & ((1 << width) - 1) for c, v in hits.items()})
            for s, hits in zip(lines, cached[arm], strict=True)
        ]
        for block in range(2):
            sample = cases[block * 1024 : (block + 1) * 1024]
            flags = {}
            for size in [768, 640, 896, 1024]:
                if any(v is True and n > size for n, v in flags.items()):
                    ok = True
                elif any(v is False and n < size for n, v in flags.items()):
                    ok = False
                else:
                    ok = cap["feasible"](sample[:size], width)
                flags[size] = ok
            # The 512 prefixes were all feasible in the original run, and
            # assigning zero to every added coefficient preserves that solution.
            status = "1" + "".join(
                "?" if flags[n] is None else str(int(flags[n])) for n in sorted(flags)
            )
            row = f"{seed} {arm} {width} {block} {status}"
            result.append(row)
            print(row, flush=True)
    (root / f"capacity-{seed}.txt").write_text("\n".join(result) + "\n")


if __name__ == "__main__":
    run(int(sys.argv[1]))
