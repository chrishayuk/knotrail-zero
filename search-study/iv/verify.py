"""Independently verify legal choices, masks, preferences and the freeze boundary."""

import csv
import gzip
import hashlib
import json
from compare import folder, options, seeds


def policy(path):
    out = []
    for row in path.read_text().splitlines():
        tag, w, _, *cells = row.split()
        assert tag == "move-term"
        out.append((float(w), [tuple(map(int, v.split(","))) for v in cells]))
    return out


def score(model, board, p):
    def holds(dy, dx, mask):
        x = p % 8 + dx
        y = p // 8 + dy
        code = (
            8
            if not (0 <= x < 8 and 0 <= y < 8)
            else {0: 1, 1: 2, -1: 4}[board.get(x + 8 * y, 0)]
        )
        return bool(code & mask)

    return sum(w for w, cells in model if all(holds(*v) for v in cells))


def audit():
    data = json.loads((folder / "map.json").read_text())
    assert len(data["rows"]) == 78 and len(data["base"]) == 64
    assert [i for i, n in enumerate(data["exposure"]) if not n] == [27, 28, 35, 36]
    for s, i, n, delta in data["rows"]:
        assert all(
            -0.00002 <= a + b <= 100.00002
            for a, b in zip(data["base"], delta, strict=True)
        )
        assert (
            abs(
                sum(n * d for n, d in zip(data["exposure"], delta, strict=True))
                / data["n"]
            )
            < 0.001
        )
        if i == 0:
            assert not n and not any(delta)
    total = 0
    for seed in seeds:
        root = folder / str(seed)
        models = [[]] + [
            policy(root / f"{g}-{i}.policy") for g in range(1, 5) for i in range(1, 4)
        ]
        with gzip.open(root / "top.gz", "rt") as f:
            for r in f:
                if r.startswith("path"):
                    continue
                game, t, mine, theirs, *masks = map(int, r.split())
                if game >= 8:
                    break
                b = {
                    j: 1 if mine >> j & 1 else -1
                    for j in range(64)
                    if (mine | theirs) >> j & 1
                }
                assert mine & theirs == 0 and len(b) == t + 4
                moves = options(b, 1)
                for terms, bits in zip(models, masks, strict=True):
                    scores = {p: score(terms, b, p) for p in moves}
                    high = max(scores.values())
                    assert sum(1 << p for p, v in scores.items() if v == high) == bits
                    total += 1
        with gzip.open(root / "top.gz", "rt") as f:
            assert sum(r.startswith("path") for r in f) == 512
    print("independent grid / text-policy decisions", total)
    rows = list(csv.DictReader((folder / "choices.csv").open()))
    lock = list(csv.DictReader((folder / "lock.csv").open()))
    assert len(rows) == 6 * 4 * 7 and len(lock) == 3 * 4 * 5
    for r in lock:
        (k,) = [
            m
            for m in rows
            if all(m[key] == r[key] for key in ["seed", "generation", "method"])
        ]
        assert k["id"] == r["id"]
    expected = hashlib.sha256(
        (folder / "frozen.json").read_bytes() + (folder / "lock.csv").read_bytes()
    ).hexdigest()
    print("selector lock", expected)
    native = list(csv.DictReader((folder / "native.csv").open()))
    assert len(native) == 36
    for row in native:
        n = int(row["iterations"]) - 1
        a, b = ([int(row[f"{tag}{k}"]) for k in range(7)] for tag in ("p", "n"))
        assert (
            sum(a) == sum(b) == n
            and abs(
                sum(abs(x - y) for x, y in zip(a, b, strict=True)) / (2 * n)
                - float(row["tv"])
            )
            < 1e-7
        )
        assert a[int(row["python"])] == max(a) and b[int(row["native"])] == max(b)
    print("native root counts", len(native))
    print("recorded game ledger validated separately by compare.py")


if __name__ == "__main__":
    audit()
