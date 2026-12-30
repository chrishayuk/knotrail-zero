"""Independent post-freeze audit. No use inside acquisition, selection or play."""

from shared_v import res, prev, store
import json
from itertools import product
import z3 as z

dirs = [(y, x) for y, x in product((-1, 0, 1), repeat=2) if x or y]
clock = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def adjacent(i, d, n=1):
    y, x = divmod(i, 8)
    y += n * d[0]
    x += n * d[1]
    return 8 * y + x if 0 <= y < 8 and 0 <= x < 8 else None


def chosen(k):
    out = []
    for line in (prev / f"review-{k}-chain.txt").read_text().splitlines():
        t = line.split()
        if t[0] == "trial":
            if t[2] == "0":
                offers = []
            offers.append(tuple(map(int, t[3:6])))
        elif t[0] == "accept":
            assert int(t[1]) == 300 + len(out)
            out.append(offers[int(t[2])])
    assert len(out) == 8
    return out


def audit(rows):
    # Overapproximate the possible pre-state of every future placement
    # that could be the first one to flip this disc. No trajectory sampling.
    checks = 0
    for d, rule in rows.items():
        for m in rule:
            # An added mark can remove a witness but must never enable one.
            assert all(not (m >> b & 1) or (m >> a & 1) for a, b in [(2, 4), (3, 5)])
        for i in range(64):
            if adjacent(i, d, -1) is None:
                continue
            for n in range(1, 8):
                if adjacent(i, d, n) is None:
                    continue
                for p, bits in zip(dirs, rule, strict=True):
                    if p == d:
                        allowed = [1] if n == 1 else [1, 2, 3]
                    elif p == (-d[0], -d[1]):
                        allowed = [1, 2, 3, 5]
                    elif adjacent(i, p) is None:
                        allowed = [0]
                    else:
                        allowed = [1, 2, 3, 4, 5]
                    assert all(bits >> q & 1 for q in allowed), (
                        i,
                        d,
                        n,
                        p,
                        bits,
                        allowed,
                    )
                    checks += len(allowed)
    return checks


def test(rows, body):
    # M is any closed set, including the least fixed point. Occupancy is
    # arbitrary, which includes boards that are not legal game histories.
    active = [z.Bool(f"disc{i}") for i in range(64)]
    color = [z.Bool(f"colour{i}") for i in range(64)]
    m = [z.Bool(f"mark{i}") for i in range(64)]
    engine = z.Solver()
    engine.set(timeout=120000)
    for i in range(64):
        alternatives = []
        for d, rule in rows.items():
            possible = [
                z.Not(active[q])
                for n in range(1, 8)
                if (q := adjacent(i, d, n)) is not None
            ]
            if not possible:
                continue
            cond = [z.Or(possible)]
            for p, bits in zip(dirs, rule, strict=True):
                q = adjacent(i, p)
                if q is None:
                    cond.append(z.BoolVal(bool(bits & 1)))
                else:
                    same = color[q] == color[i]
                    tests = [
                        z.BoolVal(False),
                        z.Not(active[q]),
                        z.And(active[q], same, z.Not(m[q])),
                        z.And(active[q], z.Not(same), z.Not(m[q])),
                        z.And(m[q], same),
                        z.And(m[q], z.Not(same)),
                    ]
                    cond.append(z.Or([v for j, v in enumerate(tests) if bits >> j & 1]))
            alternatives.append(z.And(cond))
        engine.add(z.Implies(m[i], active[i]))
        engine.add(z.Implies(z.And(active[i], z.Not(m[i])), z.Or(alternatives)))
    memo = {4: [z.BoolVal(False)] * 64}
    results = []
    for t, (parent, a, b) in enumerate(body):
        known = memo[parent]

        def test_at(i, j):
            q = adjacent(i, clock[j % 8])
            if j // 8 == 0:
                return z.BoolVal(q is None)
            assert j // 8 == 4
            return (
                z.BoolVal(False) if q is None else z.And(known[q], color[q] == color[i])
            )

        def orbit(v, r, s):
            return v // 8 * 8 + (v % 8 * s + r) % 8

        def point(i):
            terms = [
                z.And(test_at(i, orbit(a, r, s)), test_at(i, orbit(b, r, s)))
                for r in (0, 2, 4, 6)
                for s in (-1, 1)
            ]
            return z.simplify(z.Or(known[i], z.And(active[i], z.Or(terms))))

        latest = memo[300 + t] = [point(i) for i in range(64)]
        delta = z.Or([z.And(latest[i], z.Not(m[i])) for i in range(64)])
        result = engine.check(delta)
        print("closure", 300 + t, result, flush=True)
        status = {"node": 300 + t, "counterexample": str(result)}
        if result == z.sat:
            witness = engine.model()

            def flag(f):
                return z.is_true(witness.evaluate(f, model_completion=True))

            status.update(
                board="".join(
                    ("x" if flag(color[i]) else "o") if flag(active[i]) else "."
                    for i in range(64)
                ),
                closed=[i for i in range(64) if flag(m[i])],
                outside=[i for i in range(64) if flag(latest[i]) and not flag(m[i])],
            )
        results.append(status)
    return results


if __name__ == "__main__":
    files = json.loads((res / "catalogs.json").read_text())
    learned = files["0-chain-512"]
    for k in range(3):
        for arm in ["link", "chain"]:
            assert files[f"{k}-{arm}-512"] == learned
        assert chosen(k) == chosen(0)
    rows = {(y, x): v for y, x, *v in learned}
    assert len(rows) == len(learned) == 8 and set(rows) == set(dirs)
    count = audit(rows)
    proof = test(rows, chosen(0))
    store(
        "certificate.json",
        json.dumps(
            dict(
                z3=z.get_version_string(),
                marginals=count,
                monotone=True,
                rows=learned,
                body=chosen(0),
                result=proof,
            ),
            indent=2,
        )
        + "\n",
    )
