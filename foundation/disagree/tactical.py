"""Recompute treatment and placebo effects using archived records only."""

from audit8 import *
import random, itertools, functools
import audit8

audit8.finishes = functools.lru_cache(64000)(finishes)


def canon(x, y):
    return min((x, y), (-x, -y))


universe = sorted(
    {canon(b - a, c - a) for a, b, c in itertools.product(range(7), repeat=3)}
)


def run():
    t = get("transfer")
    grade = get("transfer-grade")
    assert (
        len(t["roots"])
        == len(t["moves"])
        == len(set(map(signature, t["roots"])))
        == 16384
    )
    used = {signature(p) for p, *_ in data()}
    for i in range(6):
        for wave in get(f"tape{i}"):
            used.update(signature(p) for p, *_ in wave)
    assert all(
        8 <= len(p) <= 19 and key(p[:6]) % 2 == 0 and signature(p) not in used
        for p in t["roots"]
    )
    proof = {}
    counts = Counter()
    changes = []
    for j, hits, answers in t["matches"]:
        p = t["roots"][j]
        a = int(t["moves"][j])
        assert p not in proof
        proof[p] = set()
        forbids = grade[p]
        if forbids[a] != 1:
            changes.append(
                dict(index=j, line=p, old=a, wdl=forbids, hits=hits, choices=answers)
            )
        for i, (x, y) in hits:
            assert forbids[i] == 1
            q = p + str(i)
            [b] = [m for m in legal(q) if win(q + m, True)]
            valid = False
            for sign in [-1, 1]:
                c = i + sign * y
                if int(b) != i + sign * x or not 0 <= c <= 6:
                    continue
                try:
                    kind = prove(p, i, int(b), c)
                except AssertionError:
                    continue
                if kind == "early":
                    counts["early"] += 1
                else:
                    if not (
                        len(
                            [
                                v
                                for v in legal(q + b + str(c))
                                if win(q + b + str(c) + v, True)
                            ]
                        )
                        >= 2
                    ):
                        continue
                    counts["fork"] += 1
                proof[p].add((i, x, y))
                valid = True
                break
            assert valid, (p, i, x, y)
    assert set(proof) == set(grade)

    def tally(keys, h=None):
        counts = Counter()
        for j, hits, answers in t["matches"]:
            p = t["roots"][j]
            a = int(t["moves"][j])
            y = grade[p]
            calls = [m for m, x, z in proof[p] if (x, z) in keys]
            m = (
                a
                if not calls or a in calls
                else min(calls, key=(3, 2, 4, 1, 5, 0, 6).index)
            )
            if h != None:
                assert answers[h] == m
            counts["active"] += bool(calls)
            counts["changed"] += m != a
            counts["gains"] += y[a] < 1 == y[m]
            counts["losses"] += y[m] < 1 == y[a]
        return dict(counts)

    def avg(xs):
        return {k: mean(z[k] for z in xs) for k in xs[0]}

    out = {}
    for h in range(6):
        rec = get(f"fragment{h}")
        assert rec["pin"] == t["pins"][h]
        keys = [tuple(r["offset"]) for r in rec["calls"]]
        rng = random.Random(99950 + h)
        controls = [tally(set(rng.sample(universe, len(keys)))) for _ in range(100)]
        perm = [b for a, b in keys]
        rng.shuffle(perm)
        shuffled = {canon(a, b) for (a, _), b in zip(keys, perm)}
        out[h] = dict(
            acquired=tally(set(keys), h), random=avg(controls), shuffled=tally(shuffled)
        )
    return dict(
        fits=out,
        mean={k: avg([s[k] for s in out.values()]) for k in out[0]},
        all=tally(set(universe)),
        cases=changes,
        proof=counts,
    )


if __name__ == "__main__":
    z = run()
    doc = json.dumps(z, indent=2, sort_keys=True) + "\n"
    target = L / "tactical.json"
    if "--record" in sys.argv:
        target.write_text(doc)
    else:
        assert target.read_text() == doc
    print(z["mean"], z["proof"], z["all"], z["cases"])
