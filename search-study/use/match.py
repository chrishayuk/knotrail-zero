import gzip
import random
from pathlib import Path
import numpy as np
from base import util, table, store, execute, out
from qualify import panels
from compare import seeds, roots, check, options, flipped, interval, sym
from games import initial, replay


def openings(confirm=False):
    known = set()
    for p in [
        *Path("search-study/iii/records/transfer/s1024").glob("*.exposures"),
        *(util.iv / f"results/{s}/roots.txt" for s in seeds),
        *(util.iv / f"results/channels/{i}.roots" for i in range(3)),
    ]:
        known.update(sym(*map(int, row.split())) for row in p.read_text().splitlines())

    def key(b):
        return sym(*(sum(1 << a for a in b if b[a] == s) for s in [1, -1]))

    for batch in [*roots(True).values(), *panels().values()]:
        known.update(key(replay(8, bytes.fromhex(p))[0]) for p in batch.values())
    for k in range(3):
        for line in gzip.decompress((out / f"train-{k}.gz").read_bytes()).splitlines():
            a, b = map(int, line.split()[2:4])
            if (a | b).bit_count() == 20:
                known.add(sym(a, b))
    if confirm:
        known.update(
            key(replay(8, bytes.fromhex(row.split()[1]))[0])
            for row in (out / "starts.txt").read_text().splitlines()
        )
    for file in util.out.glob("impact-*.roots"):
        known.update(
            sym(*map(int, line.split())) for line in file.read_text().splitlines()
        )
    rng = random.Random(676602 if confirm else 676301)
    result = {}
    while len(result) < (192 if confirm else 128):
        b = initial(8)
        path = []
        for i in range(16):
            s = (-1) ** i
            moves = options(b, s)
            if not moves:
                break
            a = rng.choice(moves)
            b.update(dict.fromkeys([a, *flipped(b, s, a)], s))
            path.append(a)
        if len(path) < 16 or not options(b, 1) or key(b) in known:
            continue
        known.add(key(b))
        result[(8000 if confirm else 7000) + len(result)] = bytes(path).hex()
    return result


def main():
    starts = openings()
    raw = "".join(f"{j} {s}\n" for j, s in starts.items()).encode()
    store("starts.txt", raw)
    scores = np.full((3, 5, 128, 2), -1)
    for k in range(3):
        for row in execute(f"games-{k}.gz", "play", k, raw):
            if row.startswith("probe,"):
                continue
            tag, j, a, s, z, path = row.split(",")
            j, a, s, z = map(int, [j, a, s, z])
            assert (
                tag == "game"
                and path.startswith(starts[j])
                and check(path, s, None) == z
            )
            idx = k, a, j - 7000, s
            assert scores[idx] == -1
            scores[idx] = z
        print(k, "verified", flush=True)
    assert scores.min() >= 0
    pts = scores.sum(3) * 25
    rows = []
    for a, name in enumerate(["plain", "selected", "erased", "once", "entry"]):
        x = pts[:, a]
        rows.append(
            [
                name,
                *interval(x.mean(0).tolist()),
                *interval((pts[:, 1] - x).mean(0).tolist()),
                *x.mean(1),
            ]
        )
    print(rows)
    table("match.csv", "arm score lo hi selected_minus_arm d_lo d_hi h1 h2 h3", rows)


if __name__ == "__main__":
    main()
