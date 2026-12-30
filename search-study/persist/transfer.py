"""Transfer frozen offset programmes. Only the site re-expression is refitted."""

import itertools
import json
from functools import lru_cache
from util import programs, save, table
from games import sizes, evaluate, load, replay

offsets = [(y, x) for y in range(-1, 2) for x in range(-1, 2) if y or x]


def bit(indices):
    return sum(1 << i for i in indices)


def members(mask):
    while mask:
        yield (mask & -mask).bit_length() - 1
        mask &= mask - 1


def coords(mask, n):
    return [chr(65 + a % n) + str(1 + a // n) for a in members(mask)]


@lru_cache(None)
def outside(n, y, x):
    return bit(
        i for i in range(n * n) if not (0 <= i // n + y < n and 0 <= i % n + x < n)
    )


def orbit(clause):
    return sorted(
        set(
            tuple(sorted((i * y, j * x) if k else (j * x, i * y) for y, x in clause))
            for i, j in itertools.product((-1, 1), repeat=2)
            for k in (0, 1)
        )
    )


def getsites(n, pattern):
    value = 0
    for clause in pattern:
        target = (1 << (n * n)) - 1
        for y, x in clause:
            target &= outside(n, y, x)
        value |= target
    return value


def induce(indices):
    pool = []
    for k in [1, 2]:
        for c in itertools.combinations(offsets, k):
            pattern = orbit(c)
            if getsites(8, pattern) == bit(indices) and pattern not in pool:
                pool.append(pattern)
    return sorted(pool, key=lambda v: (sum(map(len, v)), v))


def compile_rules(n, rules):
    compiled = []
    for rule in rules:
        gate = (1 << (n * n)) - 1
        link = None
        for y, x, kind in rule:
            if kind == "outside":
                gate &= outside(n, y, x)
            else:
                assert kind == "linked-same" and link is None
                link = y * n + x
                gate &= ~outside(n, y, x)
        assert link is not None
        compiled.append((gate, link))
    return compiled


def step(known, colors, rules):
    new = 0
    for gate, d in rules:
        for color in colors:
            active = known & color
            new |= gate & color & (active >> d if d >= 0 else active << -d)
    return new & ~known


def run(n, colors, start, rules, blind=False):
    known = start & (colors[0] | colors[1])
    layers = [known]
    for i in range(n * n + 1):
        added = step(known, colors, rules[0 if blind or i == 0 else 1])
        if not added:
            return layers
        known |= added
        layers.append(known)
    raise AssertionError


def colors_of(b):
    return tuple(bit(a for a, v in b.items() if v == c) for c in (1, -1))


def main():
    rows = []
    traces = []
    tests = []
    site_fits = [induce(p["base"]) for p in programs]
    assert all(x == site_fits[0] for x in site_fits)
    save("sites.json", json.dumps(site_fits[0], indent=1) + "\n")
    faults = {}
    for n in sizes:
        panel = load(n)
        for kind, paths in [("random", panel["random"]), ("stress", [panel["stress"]])]:
            results = {}
            workload = [0, 0, 0]
            stable = 0
            for k, path in enumerate(paths):
                b, stats, changed = evaluate(n, path)
                bad = bit(changed)
                stable += len(b) - len(changed)
                workload = [a + d for a, d in zip(workload, stats)]
                colors = colors_of(b)
                for i, p in enumerate(programs):
                    absolute = bit(a // 8 * n + a % 8 for a in p["base"])
                    fitted = getsites(n, site_fits[i][0])
                    assert all(getsites(n, v) == fitted for v in site_fits[i])
                    rules = [compile_rules(n, p[key]) for key in ["first", "second"]]
                    for source, sites in [
                        ("literal", absolute),
                        ("A1", 1),
                        ("refit8", fitted),
                    ]:
                        series = run(n, colors, sites, rules)
                        naive = run(n, colors, sites, rules, True)
                        for mode, idx in [
                            ("one", 2),
                            ("five", 6),
                            ("closure", -1),
                            ("blind", -1),
                        ]:
                            seq = naive if mode == "blind" else series
                            mask = seq[min(idx, len(seq) - 1)]
                            diff = mask & bad
                            item = results.setdefault((i, source, mode), [0] * 5)
                            item[0] += mask.bit_count()
                            item[1] += diff.bit_count()
                            item[2] += bool(diff)
                            item[3] += bool(mask & ~series[min(len(series) - 1, 6)])
                            item[4] = max(
                                item[4],
                                max(
                                    0,
                                    (
                                        len(seq) - 1
                                        if idx == -1
                                        else min(len(seq) - 1, idx)
                                    )
                                    - 1,
                                ),
                            )
                            if diff:
                                key = f"{n}-{source}-{mode}"
                                if key not in faults:
                                    a = next(members(diff))
                                    line = changed[a]
                                    end, _ = replay(n, path + line)
                                    assert b[a] != end[a]
                                    faults[key] = dict(
                                        program=i,
                                        sample=kind,
                                        index=k,
                                        square=a,
                                        continuation=line,
                                    )
                        if kind == "stress" and i == 2:
                            traces.append(
                                dict(
                                    size=n,
                                    source=source,
                                    first_row=[b.get(x, 0) for x in range(n)],
                                    added=[
                                        coords(v & ~(series[j - 1] if j else 0), n)
                                        for j, v in enumerate(series)
                                    ],
                                )
                            )
            for (i, source, mode), vals in results.items():
                rows.append([n, kind, i, source, mode, *vals])
            tests.append([n, kind, len(paths), *workload, stable])
            print(n, kind, workload, flush=True)
    table(
        "transfer.csv",
        "width panel model sites mode marked refuted bad_roots beyond_five max_extra",
        rows,
    )
    table("trees.csv", "width panel roots nodes passes leaves permanent", tests)
    save("long.json", json.dumps(traces, indent=1) + "\n")
    save("faults.json", json.dumps(faults, indent=1) + "\n")


if __name__ == "__main__":
    main()
