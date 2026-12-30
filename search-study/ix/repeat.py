"""Repeat the private tournament and evaluate each selection on new games."""

import sys
from itertools import permutations, product
from statistics import mean
from choose_outcomes import (
    out,
    dev,
    test,
    work,
    play,
    roster,
    pick,
    games,
    read,
    put,
    methods,
    sha,
    samples,
    panels,
)
from qualify import key
from measure import interval

private = out / "repeat-selection"
fresh = out / "repeat-test"


def exclude():
    seen = panels()
    for d in (dev, test):
        for file in d.glob("o-*.gz"):
            for _, x, y in read(file):
                seen.add(key(x, y))
    for _, x, y in read(test / "end.json.gz"):
        seen.add(key(x, y))
    return seen


def matches(d, n, seed, offset, seen):
    times = []
    d.mkdir(exist_ok=True)
    for h in range(12):
        rows = samples(False, n, seed + h, seen)
        put(d / f"o-{h}.gz", rows)
        f = work / f"{d.name}-{h}.json"
        if not f.exists():
            put(f, play(h, roster(h), d, rows, ["entry", *methods], offset + 2 * n * h))
        times.append(read(f))
        print(d.name, h, flush=True)
    if not (d / "cpu.json").exists():
        put(d / "cpu.json", times)


def report():
    old = read(dev / "selection.json")
    choices = read(private / "selection.json")
    scores = [games(h, fresh, 32) for h in range(12)]
    winners = [c["pick"] for c in choices]
    rows = []
    for h, r in enumerate(scores):
        rows.append(
            dict(
                entry=r["entry"],
                pick=r[winners[h]],
                old=r[old[h]["pick"]],
                veto=r[choices[h]["veto"]],
                private=r[choices[h]["private"]],
                expectation=mean(r[m] for m in methods),
                others=mean(r[m] for j, m in enumerate(winners) if j != h),
            )
        )
    effects = {
        m: {
            b: interval([r[m] - r[b] for r in rows])
            for b in ("entry", "expectation", "others", "private")
        }
        for m in ("pick", "old", "veto")
    }

    # All scores are multiples of 100/128. Integer units avoid tie errors.
    def points(h, j):
        return round(scores[h][winners[j]] * 128 / 100)

    blocks = []
    for b in range(3):
        group = list(range(b, 12, 3))
        blocks.append(
            [
                sum(points(h, j) for h, j in zip(group, perm))
                for perm in permutations(group)
            ]
        )
    observed = sum(points(h, h) for h in range(12))
    null = [sum(v) for v in product(*blocks)]
    tail = sum(t >= observed for t in null)
    result = dict(
        same=sum(x == r["pick"] for x, r in zip(winners, old)),
        scores=scores,
        rows=rows,
        effects=effects,
        means={k: mean(r[k] for r in rows) for k in rows[0]},
        permutation=dict(
            observed=observed, mean=mean(null), tail=tail, total=len(null)
        ),
    )
    put(fresh / "summary.json", result)
    print(result["same"], result["means"], result["permutation"])
    print(effects)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "choose":
        matches(private, 16, 94001000, 94010000, exclude())
        put(private / "selection.json", [pick(h, private, 94030000) for h in range(12)])
        put(
            private / "lock.json",
            {
                f.name: sha(f.read_bytes())
                for f in [*private.glob("*.gz"), private / "selection.json"]
            },
        )
    else:
        assert mode in ("test", "report")
        lock = read(private / "lock.json")
        assert len(lock) == 25 and all(
            sha((private / f).read_bytes()) == v for f, v in lock.items()
        )
        assert [pick(h, private, 94030000) for h in range(12)] == read(
            private / "selection.json"
        )
        if mode == "test":
            seen = exclude()
            for h in range(12):
                assert read(private / f"o-{h}.gz") == samples(
                    False, 16, 94001000 + h, seen
                )
            matches(fresh, 32, 94002000, 94020000, seen)
        report()
