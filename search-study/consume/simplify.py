"""Prove or refute simplifications over an over-approximation of the Othello input domain."""

from shared_v import table, res
import z3 as z
import json
import math
from functools import lru_cache

offsets = [(0, 1), (1, 1), (0, 2), (1, 2), (2, 2), (0, 3), (1, 3), (0, 4)]
# Five states independently per square, no reachability assumptions.
cells = [z.Int(f"s{i}") for i in range(64)]
solver = z.Solver()
solver.add(*[z.And(0 <= s, s <= 4) for s in cells])


@lru_cache(None)
def pred(square, i, k):
    dy, dx = offsets[i // 6]
    if k & 1:
        dy, dx = dx, dy
    y = square // 8 + (-dy if k & 2 else dy)
    x = square % 8 + (-dx if k & 4 else dx)
    if not (0 <= x < 8 and 0 <= y < 8):
        return z.BoolVal(i % 6 == 0)
    s = cells[8 * y + x]
    return [
        z.BoolVal(False),
        s == 0,
        z.Or(s == 1, s == 3),
        z.Or(s == 2, s == 4),
        s == 3,
        s == 4,
    ][i % 6]


@lru_cache(None)
def count(square, i, j):
    return z.simplify(
        z.Sum(
            [
                z.If(z.And(pred(square, i, t), pred(square, j, t)), 1, 0)
                for t in range(8)
            ]
        )
    )


def sat(expr):
    v = z.simplify(expr)
    if z.is_false(v):
        return False
    if z.is_true(v):
        return True
    answer = solver.check(v)
    assert answer != z.unknown
    return answer == z.sat


def analyze(k, terms=None):
    if terms is None:
        terms = json.loads((res / f"learning-{k}.json").read_text())["promote"]
    rows = []
    chains = {0: []}
    models = {}
    parent = 0
    # Each consumer is invariant to D4 because its count sums over the complete orbit.
    # Check all 64 locations without quotienting the symmetries.
    for label, a, b, gate, dep, w in terms:
        chain = chains[dep] + [label]
        chains[label] = chain
        raw = [count(s, a, b) for s in range(64)]
        model = (
            raw
            if not dep
            else [z.simplify(z.If(m > 0, r, 0)) for m, r in zip(models[dep], raw)]
        )
        models[label] = model
        live = any(sat(v > 0) for v in model)
        constant = all(not sat(v != model[0]) for v in model) and not z.z3util.get_vars(
            model[0]
        )
        required = []
        if dep and live:
            for ancestor in chain[:-1]:
                # Removing one activation from the conjunction while keeping every other condition.
                conditions = [
                    next((left, r) for id, left, r, *_ in terms if id == n)
                    for n in chain
                    if n != ancestor
                ]
                if any(
                    sat(
                        z.And(
                            model[s] == 0,
                            *[count(s, left, r) > 0 for left, r in conditions],
                        )
                    )
                    for s in range(64)
                ):
                    required.append(ancestor)
        ratio = None
        parent = 0
        if dep and live:
            for prior in reversed(chain[:-1]):
                z0 = models[prior]
                # At the first reachable firing, fix the only possible rational coefficient.
                for p, q in zip(model, z0):
                    if sat(p > 0):
                        if solver.check(p > 0) != z.sat:
                            raise AssertionError()
                        v = solver.model()
                        x, y = [
                            v.evaluate(i, model_completion=True).as_long()
                            for i in (p, q)
                        ]
                        d = math.gcd(x, y)
                        x //= d
                        y //= d
                        break
                if all(not sat(m * y != n * x) for m, n in zip(model, z0)):
                    ratio = (x, y)
                    parent = prior
                    break
        if ratio is None:
            ratio = (0, 0)
        rows.append(
            [
                k,
                label,
                dep,
                len(chain),
                int(live),
                int(constant),
                " ".join(map(str, required)),
                len(required),
                parent,
                *ratio,
                w,
            ]
        )
    return rows


if __name__ == "__main__":
    data = []
    for k in range(6):
        rows = analyze(k)
        data += rows
        print(k, len(rows), [r[1] for r in rows if r[8]], flush=True)
    r = next(r for r in data if r[:2] == [1, 1044])
    assert r[8:11] == [1024, 2, 1]
    table(
        "algebra.csv",
        "stream term dependency depth possible constant needed distinct_gates proportional_to numerator denominator weight",
        data,
    )
