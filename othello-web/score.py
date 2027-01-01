"""Independent legality, opening, result and uncertainty accounting on the export."""

import hashlib
import math
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
from panel import names, opps, openings, apply, start, options
from functools import lru_cache

p = Path(__file__).resolve().parent


def rows(d):
    assert len(d) == 48 and set(d) == {(i, s) for i in range(24) for s in range(2)}
    pairs = [(d[i, 0] + d[i, 1]) / 4 for i in range(24)]
    avg = statistics.mean(pairs)
    err = (
        1.96 * statistics.stdev(pairs) / math.sqrt(24)
        if len(set(pairs)) > 1
        else math.sqrt(math.log(40) / 48)
    )
    c = Counter(d.values())
    return dict(
        games=48,
        wins=c[2],
        draws=c[1],
        losses=c[0],
        pct=round(100 * avg, 3),
        low=round(max(0, 100 * (avg - err)), 3),
        high=round(min(100, 100 * (avg + err)), 3),
    )


def replay(path):
    b = start()
    for i, m in enumerate(bytes.fromhex(path)):
        apply(b, "BW"[i % 2], m)
    return b, "BW"[(len(path) // 2) % 2]


def move(b, c, m):
    new = list(b)
    apply(new, c, m)
    return -solve("".join(new), "W" if c == "B" else "B")


@lru_cache(24000)
def solve(b, c):
    ms = options(b, c)
    other = "W" if c == "B" else "B"
    if not ms:
        return (
            -solve(b, other)
            if options(b, other)
            else int(b.count(c) > b.count(other)) - int(b.count(c) < b.count(other))
        )
    return max(move(b, c, m) for m in ms)


def main():
    d = json.loads((p / "evidence/panel.json").read_text())
    assert (
        hashlib.sha256((p / "v1/othello.wasm").read_bytes()).hexdigest() == d["engine"]
    )
    assert d["players"] == names and list(d["games"]) == opps
    assert d["starts"] == [a.hex() for b, a in openings()]
    games = []
    for opp, panel in d["games"].items():
        results = {k: {} for k in names}
        for name, j, s, z, path in panel:
            assert path.startswith(d["starts"][j])
            b, c = replay(path)
            assert not options(b, "B") and not options(b, "W")
            m = (b.count("B") - b.count("W")) * (-1) ** s
            assert z == 1 + int(m > 0) - int(m < 0) and (j, s) not in results[name]
            results[name][j, s] = z
        for name in names:
            games.append(
                dict(
                    player=name,
                    opponent=opp,
                    simulations=100
                    if name in ("uct", "leaf", "guided", "champion")
                    else 0,
                    **rows(results[name]),
                )
            )
    print("Verified games", sum(x["games"] for x in games), flush=True)
    assert len(set(row[0] for row in d["exam"])) == 1024
    accuracy = {k: 0 for k in names}
    for path, flat, decisions in d["exam"]:
        b, c = replay(path)
        truth = dict(zip(flat[::2], flat[1::2], strict=True))
        assert b.count(".") == 6 and set(truth) == set(options(b, c))
        if "--solve" in sys.argv:
            assert all(move(b, c, m) == v for m, v in truth.items())
        for k, m in zip(names, decisions, strict=True):
            accuracy[k] += int(truth[m] == max(truth.values()))
    print("Endgames", accuracy, flush=True)

    def interval(n):
        z = 1.96
        a = n / 1024
        delta = z * math.sqrt(a * (1 - a) / 1024 + z * z / (4 * 1024**2))
        return [
            round(100 * (a + z * z / 2048 + sign * delta) / (1 + z * z / 1024), 3)
            for sign in [-1, 1]
        ]

    summaries = [
        dict(
            player=k,
            correct=n,
            n=1024,
            pct=round(100 * n / 1024, 3),
            wilson95=interval(n),
        )
        for k, n in accuracy.items()
    ]
    path = p / "v1/data/calibration.json"
    raw = (
        json.dumps(
            dict(engine=d["engine"], matches=games, endgames=summaries), indent=1
        )
        + "\n"
    )
    if "--write" in sys.argv:
        path.write_text(raw)
    else:
        assert path.read_text() == raw
    for name in names:
        print(name, [r["pct"] for r in games if r["player"] == name])


if __name__ == "__main__":
    main()
