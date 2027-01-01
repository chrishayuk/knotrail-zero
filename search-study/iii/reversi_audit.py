"""Independent rules replay, paired intervals and post-fit action inspection."""

from pathlib import Path
from collections import defaultdict, Counter
import sys
import statistics
import csv
import io
import math

root = Path("search-study/iii/records/transfer")


if __name__ == "__main__" and len(sys.argv) > 1:
    root = root / ("s" + sys.argv[1])


def flipped(board, side, p):
    if p in board:
        return []
    result = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == dy == 0:
                continue
            x, y = p % 8 + dx, p // 8 + dy
            line = []
            while 0 <= x < 8 and 0 <= y < 8 and board.get(x + 8 * y) == -side:
                line.append(x + 8 * y)
                x += dx
                y += dy
            if line and 0 <= x < 8 and 0 <= y < 8 and board.get(x + 8 * y) == side:
                result.extend(line)
    return result


def options(b, side):
    return [p for p in range(64) if flipped(b, side, p)]


def check(seq, seat, profile):
    b = {28: 1, 35: 1, 27: -1, 36: -1}
    side = 1
    for i, p in enumerate(bytes.fromhex(seq)):
        if p == 64:
            assert not options(b, side) and options(b, -side)
        else:
            assert p < 64
            captured = flipped(b, side, p)
            assert captured
            if i >= 8 and i % 2 == seat and profile is not None:
                choices = options(b, side)
                boundary = {0, 7, 56, 63}
                if len(choices) > 1:
                    count = len(boundary.intersection(choices))
                    if count:
                        profile.update(
                            n=1, took=int(p in boundary), random=count / len(choices)
                        )
            for q in captured + [p]:
                b[q] = side
        side = -side
    assert not options(b, side) and not options(b, -side)
    z = sum(b.values()) * (-1) ** seat
    return 1 + (z > 0) - (z < 0)


def save(name, header, rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header.split())
    writer.writerows(rows)
    p = root / name
    if p.exists():
        assert stream.getvalue() == p.read_text()
    else:
        p.write_text(stream.getvalue())


def interval(scores):
    m = statistics.mean(scores)
    d = 1.96 * statistics.stdev(scores) / math.sqrt(len(scores))
    return [round(v, 4) for v in (m, m - d, m + d)]


if __name__ == "__main__":
    games = defaultdict(list)
    references = {}
    profiles = []
    for seed in range(421021, 421024):
        prof = Counter()
        cases = defaultdict(dict)
        with (root / f"{seed}-games.csv").open() as f:
            for row in csv.DictReader(f):
                k, seat, opp, z = (
                    int(row[x]) for x in ["pair", "seat", "opponent", "score_twice"]
                )
                line = row["line"]
                assert references.setdefault(k, line[:16]) == line[:16]
                assert check(line, seat, prof if opp == 30 else None) == z
                assert (k, seat) not in cases[opp]
                cases[opp][k, seat] = z
        for opp, t in cases.items():
            assert len(t) == 256
            games[opp].append([25 * (t[k, 0] + t[k, 1]) for k in range(128)])
        profiles.append([seed, prof["n"], prof["took"], round(prof["random"], 3)])
    assert len(set(references.values())) == 128
    out = []
    for opp, runs in games.items():
        assert len(runs) == 3
        for seed, scores in enumerate(runs, 421021):
            out.append([opp, seed, *interval(scores)])
        out.append(
            [
                opp,
                "mean",
                *interval(list(map(statistics.mean, zip(*runs, strict=True)))),
            ]
        )
    save("strength.csv", "opponent seed score lo hi", out)
    save("preferences.csv", "seed offered took uniform_expected", profiles)


def sym(a, b):
    def apply(n, k, f):
        bits = 0
        for i in range(64):
            if n >> i & 1:
                x, y = i % 8, i // 8
                if f:
                    x = 7 - x
                for _ in range(k):
                    x, y = y, 7 - x
                bits |= 1 << (y * 8 + x)
        return bits

    return min(
        (apply(a, k, f), apply(b, k, f)) for k in range(4) for f in [True, False]
    )
