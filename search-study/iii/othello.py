"""Adapter validation and cross-game audit. Discovery runs as a separate process."""

import subprocess
import csv
import hashlib
import io
from pathlib import Path

source = Path("examples/discover.rs")
assert (
    hashlib.sha256(source.read_bytes()).hexdigest()
    == "e6cc26cdf762c57f05aa4087b048ebd0ec1940a289cff0806ae4615b8e44d0ff"
)
lab = Path("work/iii")
records = Path("search-study/iii/records/transfer")
records.mkdir(exist_ok=True, parents=True)


def invoke(name, *args, data=""):
    return subprocess.check_output(
        [str(lab / name), *map(str, args)], input=data, text=True
    )


def emit(name, header, rows):
    p = records / name
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    if p.exists():
        assert p.read_text() == f.getvalue()
    else:
        p.write_text(f.getvalue())


# Separate array implementation, used for auditing sampled games with passes.
def audit(row):
    a, b, t, z, _, line = row.split()
    s = {28: 1, 35: 1, 27: -1, 36: -1}

    def legal(side):
        result = {}
        for pos in set(range(64)) - s.keys():
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == dy == 0:
                        continue
                    x, y = pos % 8 + dx, pos // 8 + dy
                    taken = []
                    while 0 <= x < 8 and 0 <= y < 8 and s.get(x + 8 * y) == -side:
                        taken.append(x + 8 * y)
                        x += dx
                        y += dy
                    if taken and 0 <= x < 8 and 0 <= y < 8 and s.get(x + 8 * y) == side:
                        result.setdefault(pos, []).extend(taken)
        return result

    def plane(side):
        return sum(1 << k for k, v in s.items() if v == side)

    who = 1
    for j in range(0, len(line), 2):
        choices = legal(who)
        if line[j : j + 2] == "--":
            assert not choices and legal(-who)
        else:
            p = int(line[j : j + 2], 16)
            if j + 2 == len(line):
                assert (plane(who), plane(-who)) == (int(a, 16), int(b, 16))
            for q in choices[p] + [p]:
                s[q] = who
        who = -who
    assert not legal(1) and not legal(-1)
    assert plane(-who) == int(t, 16)
    total = sum(s.values()) * (-who)
    assert (total > 0) - (total < 0) == int(z)


def placements(m):
    cells = [(i % 8, i // 8) for i in range(64) if m >> i & 1]
    w = max(x for x, y in cells)
    h = max(y for x, y in cells)
    return {
        sum(1 << ((w - x if reflect else x) + u + 8 * (y + v)) for x, y in cells)
        for reflect in (0, 1)
        for u in range(8 - w)
        for v in range(8 - h)
    }


def run():
    rows = []
    snapshots = []
    for seed in (308001, 308002, 308003, 308005):
        text = invoke("othello", "generate", seed, 2048)
        games = text.splitlines()
        assert len(games) == 2048
        for row in games[::137]:
            audit(row)
        data = [" ".join(x.split()[:2]) + "\n" for x in games]
        snapshots.append(data)
        rows.append(
            [
                seed,
                hashlib.sha256(text.encode()).hexdigest(),
                len(set(data)),
                sum(int(g.split()[4]) for g in games),
            ]
        )
    emit("inputs.csv", "seed sha256 unique_mover_oriented passes", rows)
    labels = [
        tuple(int(s, 16) if i < 3 else int(s) for i, s in enumerate(x.split()))
        for x in invoke("othello", "labels", data="".join(snapshots[-1])).splitlines()
    ]
    results = []
    for j, data in enumerate(snapshots[:3]):
        for n in [32, 128, 512, 2048]:
            stats = invoke("discover", 8, 8, data="".join(data[:n])).splitlines()
            _, total, absent = stats.pop().split()
            shapes = [int(x.split()[0], 16) for x in stats]
            falsified = 0
            all_masks = set()
            for m in shapes:
                ps = placements(m)
                all_masks.update(ps)
                falsified += any(
                    a & p == p or b & p == p for a, b, _, _ in labels for p in ps
                )
            cm = [0] * 4
            for a, b, t, z in labels:
                hit = any(t & p == p and a & p != p for p in all_masks)
                cm[2 * int(z == -1) + hit] += 1
            results.append([308001 + j, n, total, absent, len(shapes), falsified, *cm])
            print(results[-1], flush=True)
    emit(
        "othello.csv",
        "seed games candidates absent selected contradicted tn fp fn tp",
        results,
    )


run()
