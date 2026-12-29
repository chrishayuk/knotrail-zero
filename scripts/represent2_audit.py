"""Independent integer bitsets over colour planes. No game-line predicates."""

from collections import Counter
import csv
from itertools import combinations
from privileged_data import save
from represent2_mine import samples, root


def select(name, n):
    # Occurrences summed over both reflections, not distinct source games.
    return {
        int(row["shape"], 16)
        for row in csv.DictReader((root / f"mine-{name}.csv").read_text().splitlines())
        if int(row["minimum"]) >= max(32, n / 10)
    }


def normalized(cells):
    x = min(i % 7 for i in cells)
    y = min(i // 7 for i in cells)
    w = max(i % 7 for i in cells)
    return min(
        sum(1 << (8 * (i // 7 - y) + dx) for i, dx in zip(cells, offsets))
        for offsets in [[i % 7 - x for i in cells], [w - i % 7 for i in cells]]
    )


def planes(lines):
    data = [0] * 42
    for j, s in enumerate(lines):
        heights = [0] * 7
        for k, x in enumerate(map(int, s)):
            data[7 * heights[x] + x] |= 1 << (2 * j + k % 2)
            heights[x] += 1
    return data


def independent(lines, k):
    p = planes(lines)
    seen = Counter()
    total = Counter()
    for group in combinations(range(42), k):
        occupied = p[group[0]]
        for i in group[1:]:
            occupied &= p[i]
        key = normalized(group)
        total[key] += 1
        if occupied:
            seen[key] += 1
    return {g: v for g, v in total.items() if g not in seen}, len(total)


def verify(lines, shapes):
    p = planes(lines)
    for m, counts in shapes.items():
        indices = [i for i in range(48) if m >> i & 1]
        support = [0] * len(indices)
        for y in range(6 - max(indices) // 8):
            w = max(i % 8 for i in indices)
            for x in range(7 - w):
                for flip in (False, True):
                    col = [
                        p[7 * (y + i // 8) + x + (w - i % 8 if flip else i % 8)]
                        for i in indices
                    ]
                    for k, a in enumerate(col):
                        bits = -1
                        for j, b in enumerate(col):
                            if j != k:
                                bits &= b
                        assert not a & bits
                        support[k] += bits.bit_count()
        assert counts == support


if __name__ == "__main__":
    d = samples()
    full = list(d.values())
    records = list(csv.DictReader((root / "mine-full.csv").read_text().splitlines()))
    for k in range(2, 5):
        missing, total = independent(full, k)
        rows = [r for r in records if int(r["arity"]) == k]
        assert int(rows[0]["orbits"]) == total and int(rows[0]["absent"]) == len(
            missing
        )
        assert set(missing) == {int(r["shape"], 16) for r in rows[1:]}
        print(k, total, missing)
    verify(
        full,
        {
            int(r["shape"], 16): list(map(int, r["deletions"].split("/")))
            for r in records
            if int(r["rank"])
        },
    )
    output = "sample,boards,orbits,absent,accepted,masks\n"
    for name, n in (
        [(str(k), sum(i < k for _, i in d)) for k in (8, 32, 128, 512)]
        + [("full", len(d))]
        + [(str(k), sum(i == k for i, _ in d)) for k in (301001, 301002, 301003)]
        + [("shuffle", len(d))]
    ):
        data = [
            row
            for row in csv.DictReader(
                (root / f"mine-{name}.csv").read_text().splitlines()
            )
            if row["rank"] == "0"
        ]
        shapes = select(name, n)
        output += (
            f"{name},{n},{sum(int(r['orbits']) for r in data)},{sum(int(r['absent']) for r in data)},{len(shapes)},"
            + "/".join(f"{m:x}" for m in sorted(shapes))
            + "\n"
        )
    save(root / "discovery.csv", output)
    print(output)
