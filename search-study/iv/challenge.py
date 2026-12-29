"""Post-freeze falsification only. No learner imports this verifier."""

from collections import Counter
import gzip
import sys
import subprocess
import numpy as np
from chain import programs, steps
from compare import folder, flipped, options, table, write, sym
from extend import predict


def at(a, dy, dx):
    y, x = divmod(a, 8)
    y += dy
    x += dx
    return 8 * y + x if 0 <= y < 8 and 0 <= x < 8 else None


def segments(target):
    # Both endpoints are indispensable. One is empty before the move,
    # the other belongs to the moving side. Every interior disc flips.
    for dy, dx in [(1, 1), (1, 0), (0, 1), (1, -1)]:
        left = []
        for j in range(1, 8):
            a = at(target, -dy * j, -dx * j)
            if a is None:
                break
            left.append(a)
            right = []
            for k in range(1, 8):
                b = at(target, dy * k, dx * k)
                if b is None:
                    break
                right.append(b)
                yield set(left + right)


def possible(rule, support):
    for target in range(64):
        protected = set()
        for dy, dx, test in rule:
            a = at(target, dy, dx)
            assert test in ("outside", "linked-same")
            if test == "outside":
                if a is not None:
                    break
            elif a in support:
                protected.add(a)
            else:
                break
        else:
            yield target, protected


def geometry():
    rows = []
    for p in programs:
        base = set(p["base"])

        def examine(stage, i, cases):
            n = count = escaping = 0
            for a, protected in cases:
                n += 1
                for ray in segments(a):
                    count += 1
                    escaping += ray.isdisjoint(protected)
            assert n and (escaping == 0 if stage != "blind" else escaping > 0)
            rows.append([p["seed"], stage, i, n, count, escaping])

        for a in sorted(base):
            examine("site", a, [(a, set())])
        reachable = set(base)
        for i, r in enumerate(p["first"]):
            examine("first", i, possible(r, base))
            reachable.update(a for a, _ in possible(r, base))
        for i, r in enumerate(p["first"]):
            examine("blind", i, possible(r, reachable))
        # Overapproximate every potential source, ignoring occupancy.
        while True:
            more = {a for r in p["second"] for a, _ in possible(r, reachable)}
            if more <= reachable:
                break
            reachable |= more
        for i, r in enumerate(p["second"]):
            examine("iterated", i, possible(r, reachable))
    table("geometry.csv", "seed stage clause placements segments unblocked", rows)


def exhaustive(b, side, counts):
    counts["nodes"] += 1
    ops = options(b, side)
    if not ops:
        if not options(b, -side):
            counts["leaves"] += 1
            return set()
        counts["passes"] += 1
        return exhaustive(b, -side, counts)
    any_change = set()
    for a in ops:
        moves = flipped(b, side, a)
        any_change.update(moves)
        successor = b | dict.fromkeys(moves + [a], side)
        any_change.update(exhaustive(successor, -side, counts))
    return any_change


def endings():
    path = folder / "challenge.gz"
    if not path.exists():
        assert "run" in sys.argv
        raw = subprocess.check_output(
            ["work/iv/rules", "generate", "672007", "160"], text=True
        )
        write(
            path,
            gzip.compress(
                "".join(s.split()[-1] + "\n" for s in raw.splitlines()).encode(),
                mtime=0,
            ),
        )
    seen = set()
    examples = []
    for line in gzip.decompress(path.read_bytes()).decode().splitlines():
        b = {28: 1, 35: 1, 27: -1, 36: -1}
        side = 1
        for i in range(0, len(line), 2):
            pair = line[i : i + 2]
            if pair == "--":
                assert not options(b, side) and options(b, -side)
            else:
                a = int(pair, 16)
                moves = flipped(b, side, a)
                assert moves and a < 64
                b.update(dict.fromkeys(moves + [a], side))
            side = -side
            if len(b) == 60:
                break
        if len(b) != 60:
            continue
        key = sym(*(sum(1 << a for a in b if b[a] == who) for who in (side, -side)))
        if key in seen:
            continue
        seen.add(key)
        counts = Counter()
        changed = exhaustive(b, side, counts)
        examples.append((line[: i + 2], counts, b, changed))
        if len(seen) == 128:
            break
    assert len(examples) == 128
    table(
        "trees.csv",
        "path nodes leaves passes changes",
        [
            [line, c["nodes"], c["leaves"], c["passes"], sum(1 << a for a in diff)]
            for line, c, _, diff in examples
        ],
    )
    data = (
        np.array([[b.get(a, 0) for a in range(64)] for _, _, b, _ in examples]),
        np.array([[a in d for a in range(64)] for _, _, _, d in examples]),
    )
    b, y = data
    stable = (b != 0) & ~y
    table(
        "permanent.csv",
        "occupied permanent volatile",
        [[int((b != 0).sum()), int(stable.sum()), int(((b != 0) & y).sum())]],
    )
    rows = []
    records = []
    for p in programs:
        layers = list(steps(data, p))
        base = (b != 0) & np.isin(np.arange(64), p["base"])

        for key, mask in [
            ("base", base),
            ("first", layers[0] & ~base),
            ("second", layers[1] & ~layers[0]),
            ("later", layers[-1] & ~layers[1]),
            ("total", layers[-1]),
            ("blind", list(steps(data, p, True))[-1]),
        ]:
            errors = (mask & y).sum()
            assert errors > 0 if key == "blind" else errors == 0
            rows.append(
                [p["seed"], key, mask.sum(), errors, (mask & y).any(axis=1).sum()]
            )
        for stage, support, clauses in [
            ("site", None, p["base"]),
            ("first", base, p["first"]),
            ("blind", layers[0], p["first"]),
            ("second", layers[0], p["second"]),
        ]:
            for i, r in enumerate(clauses):
                hits = (
                    (base & (np.arange(64) == r))
                    if stage == "site"
                    else predict(data, support, [r])
                )
                errors = hits & y
                assert hits.any() and bool(errors.any()) == (stage == "blind")
                records.append(
                    [
                        p["seed"],
                        stage,
                        i,
                        hits.sum(),
                        errors.sum(),
                        errors.any(axis=1).sum(),
                    ]
                )
    table(
        "attacks.csv", "seed stage clause predictions refuted affected_roots", records
    )
    table("challenge.csv", "seed level predictions refuted affected_roots", rows)
    print(sum((x[1] for x in examples), Counter()), flush=True)


if __name__ == "__main__":
    geometry()
    endings()
