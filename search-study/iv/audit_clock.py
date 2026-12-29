"""Read-only transcript referee. Use with Python 3.10+, without either engine."""

from pathlib import Path
import argparse
import hashlib
import math
import statistics


def game(path):
    heights = [0] * 7
    boards = [0, 0]
    assert 7 <= len(path) <= 42
    for turn, x in enumerate(map(int, path)):
        assert x < 7 and heights[x] < 6
        boards[turn % 2] |= 1 << (x * 7 + heights[x])
        heights[x] += 1
        b = boards[turn % 2]
        if any(b & (b >> d) & (b >> (2 * d)) & (b >> (3 * d)) for d in (1, 6, 7, 8)):
            assert turn + 1 == len(path)
            return turn % 2
    assert len(path) == 42
    return None


def validate(raw, ms, k, prefix):
    lines = raw.decode("ascii").splitlines()
    assert len(lines) == 2
    points = 0
    costs = [[], []]
    counts = [[], []]
    for side, line in enumerate(lines):
        m, i, path, z, *clock = line.split()
        assert int(m) == ms and int(i) == 2 * k + side and path.startswith(prefix)
        assert len(clock) == len(path) - 6
        w = game(path)
        assert int(z) == (1 if w is None else 2 * int(w == side))
        points += 2 - int(z)
        credit = [0.0, 0.0]
        for t, reading in enumerate(clock):
            idx = (t + side) % 2
            n, time = reading.split("/")
            us = float(time)
            assert int(n) > 0 and 0 < us < math.inf
            counts[idx].append(int(n))
            costs[idx].append(us)
            credit[idx] += ms * 1000 - us
            assert credit[idx] <= 0.01 * (1 + t // 2)
    return 25 * points, costs, counts


def digest(data):
    return hashlib.sha256(data).hexdigest()


def audit(root, openings, smoke=False, complete=False):
    assert __debug__
    manifest = (root / "inputs.txt").read_bytes()
    starts = openings.read_bytes()
    assert (
        digest(starts) + "  results/championship2/openings.txt"
        in manifest.decode().splitlines()
    )
    prefixes = starts.decode().splitlines()
    assert len(prefixes) == 512 and all(len(x) == 6 for x in prefixes)
    sizes = {25: 2} if smoke else {25: 256, 100: 512, 250: 512, 500: 512, 1000: 512}
    files = set(root.glob("*.pair"))
    expected = []
    for k in range(max(sizes.values())):
        row = [ms for ms, n in sizes.items() if k < n]
        offset = k % len(row)
        expected.extend(root / f"{ms}-{k}.pair" for ms in row[offset:] + row[:offset])
    assert files == set(expected[: len(files)]), "Unexpected pair, missing pair or gap"
    index = [digest(manifest) + "  inputs.txt"]
    if complete:
        assert len(files) == len(expected)
    for ms, n in sizes.items():
        scores = []
        times = [[], []]
        sims = [[], []]
        for k in range(n):
            path = root / f"{ms}-{k}.pair"
            if path not in files:
                break
            raw = path.read_bytes()
            index.append(digest(raw) + "  " + path.name)
            points, us, counts = validate(raw, ms, k, prefixes[k])
            scores.append(points)
            for side in range(2):
                times[side].extend(us[side])
                sims[side].extend(counts[side])
        print(ms, len(scores), "/", n, "pairs")
        if len(scores) == n:
            mean = statistics.mean(scores)
            radius = 1.96 * statistics.stdev(scores) / math.sqrt(n)
            print(
                "Zero score and 95% opening interval",
                mean,
                mean - radius,
                mean + radius,
            )
            for j, label in enumerate(["ARENA", "Zero"]):
                print(
                    label,
                    "mean us",
                    statistics.mean(times[j]),
                    "simulations",
                    statistics.mean(sims[j]),
                )
    return ("\n".join(index) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--openings", type=Path, default=Path("results/championship2/openings.txt")
    )
    parser.add_argument("--complete", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--write-index", type=Path)
    args = parser.parse_args()
    data = audit(args.folder, args.openings, args.smoke, args.complete)
    print("Index SHA256", digest(data))
    if args.write_index:
        with args.write_index.open("xb") as f:
            f.write(data)
