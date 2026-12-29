"""Examine frozen conflict models after fitting. Never emit solver-derived weights."""

from collections import Counter
from structure_pairs import root, cap, data, options, possible
from pathlib import Path
import csv


def lines(p):
    return (root / p).read_text().splitlines()


def models():
    return [
        Path(r.split()[1]) for r in lines("students.sha256") if r.endswith(".model")
    ]


def key(s):
    b = cap["distinct"](s)
    return min(b, b[::-1])


def seen(seed):
    keys = set()
    for line in Path(f"work/zero-iii/path-{seed}.txt").read_text().splitlines():
        g, s, _, *f = line.split()
        if int(g) >= 1024:
            break
        keys.add(key(s))
        n = sum(s.count(str(c)) < 6 for c in range(7))
        for branch in f[2 * n + 1 : -2 : 2]:
            for i in range(1, len(branch) + 1):
                keys.add(key(s + branch[:i]))
    return keys


def main():
    labels = dict(r.split() for r in lines("conflict-labels.txt"))

    def optimal(s):
        v = labels[s]
        best = next(c for c in "WDL" if c in v)
        return tuple(i for i, x in enumerate(v) if x == best)

    def sig(m):
        return dict(zip(labels, cap["features"](labels, m), strict=True))

    base = sig(None)
    truths = {}
    hard = {}
    used = {}
    out = []
    for seed in range(301001, 301004):
        cases = data(seed)
        used[seed] = seen(seed)
        pairs = []
        distinct = set()
        stats = Counter()
        for r in lines(f"pairs-{seed}.txt"):
            s, a, b, t, c, d, strict, close, loose, future = r.split()
            a, b, c, d = map(int, (a, b, c, d))
            assert a == cases[s][0] and c == cases[t][0]
            assert (
                base[s][a] == base[t][d]
                and base[s][b] == base[t][c]
                and (a > b or c > d)
            )
            assert s not in distinct and t not in distinct and s != t
            distinct.update((s, t))
            w1, w2 = optimal(s), optimal(t)
            # Booleans only. Hypothetical linear witnesses never reach a player.
            ok = possible(base, [s, t], [w1, w2])
            both = a in w1 and c in w2
            contest = all(len(set(labels[k]) - {"X"}) > 1 for k in (s, t))
            stats.update(
                total=1,
                close=int(close),
                loose=int(loose),
                future=int(future),
                soluble=int(ok),
                both=int(both),
                contested=int(contest),
                contested_bad=int(contest and not ok),
                both_bad=int(both and not ok),
                both_flexible=int(both and ok),
                hard_both=int(both and close == "0"),
                hard_bad=int(not ok and close == "0"),
            )
            out.append(f"{seed} {s} {t} {int(ok)} {int(both)} {int(contest)}")
            if close == "0":
                pairs.append((s, a, b, t, c, d))
                for k in (s, t):
                    truths[k] = options(cases[k])[1]
        for r in lines(f"cycles-{seed}.txt"):
            boards = r.split()[::3]
            opts = [options(cases[k]) for k in boards]
            print(
                "Cycle feasibility",
                boards,
                [possible(base, boards, ts) for ts in zip(*opts)],
                "solver",
                possible(base, boards, [optimal(s) for s in boards]),
            )
        print(seed, stats, flush=True)
        hard[seed] = pairs
    (root / "theory.txt").write_text("\n".join(out) + "\n")
    outputs = {
        m: dict(zip(labels, map(int, seq[-len(labels) :]), strict=True))
        for m, seq in (line.split() for line in lines("panel.txt"))
    }
    with (root / "integration.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "model source group pairs separated feasible chose_both accepted_both optimal_both".split()
        )
        for m in models():
            name = m.stem
            if name == "direct":
                continue
            owner = int(name.split("-")[-1])
            v = sig(m)
            for seed, pairs in hard.items():
                stats = Counter()
                for s, a, b, t, c, d in pairs:
                    if owner != seed and (
                        key(s) in used[owner] or key(t) in used[owner]
                    ):
                        continue
                    separated = any(
                        v[k][x] != v[j][y]
                        for k, x, j, y in [(s, a, t, d), (s, b, t, c)]
                    )
                    # Verify full feasibility after growth, not just separation.
                    can = (
                        cap["feasible"](
                            [(s, a, v[s]), (t, c, v[t])],
                            len(m.read_text().splitlines()) - 1,
                        )
                        if separated
                        else False
                    )
                    assert can is not None
                    pred = outputs[name]
                    both = pred[s] == a and pred[t] == c
                    assert can or not both
                    stats.update(
                        n=1,
                        split=int(separated),
                        can=int(can),
                        both=int(both),
                        either=int(pred[s] in truths[s] and pred[t] in truths[t]),
                        right=int(all(pred[x] in optimal(x) for x in [s, t])),
                    )
                w.writerow(
                    [
                        name,
                        seed,
                        "own" if owner == seed else "other",
                        *[
                            stats[k]
                            for k in ["n", "split", "can", "both", "either", "right"]
                        ],
                    ]
                )


if __name__ == "__main__":
    main()
