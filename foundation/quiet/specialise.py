"""Prove a Cartesian set of admissible current-column values per strategy.
Only the compiler sees prefixes. The player gets comparisons and reply edges.
"""

from qbase import *
from functools import lru_cache

ALL = (1 << 127) - 1


def encoded(p):
    c = [1] * 7
    for i, m in enumerate(map(int, p)):
        c[m] = 2 * c[m] + int(i % 2 == len(p) % 2)
    return c


def lines():
    for x in range(7):
        for y in range(6):
            for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]:
                if not (0 <= x + 3 * dx < 7 and 0 <= y + 3 * dy < 6):
                    continue
                a = defaultdict(int)
                for j in range(4):
                    a[x + j * dx] |= 1 << (y + j * dy)
                yield tuple(a.items())


through = [[w for w in lines() if i in dict(w)] for i in range(7)]


@lru_cache(None)
def allowed(tail, y, colour):
    result = 0
    for c in range(1, 128):
        stack = bin(c)[3:] + tail
        if (
            len(stack) <= 6
            and all(
                int(stack[i]) == colour
                for i in range(6)
                if y >> i & 1 and i < len(stack)
            )
            and y < (1 << len(stack))
        ):
            result |= 1 << (c - 1)
    return result


@lru_cache(None)
def room(d):
    return sum(1 << (c - 1) for c in range(1, 128) if c.bit_length() - 1 + d <= 6)


def compile_rule(row):
    p, a, n, k, w, _ = row
    sample = [1 << (x - 1) for x in encoded(p)]
    masks = [ALL] * 7
    avoid = set()
    must = set()
    own = int(n > 0)
    trace = [""] * 7

    def push(j, v):
        trace[j] += str(v)
        masks[j] &= room(len(trace[j]))

    def pop(j):
        trace[j] = trace[j][:-1]

    def safe(j):
        # A defending line newly completed through file j must be blocked.
        for line in through[j]:
            terms = tuple((x, allowed(trace[x], ys, 1 - own)) for x, ys in line)
            if all(masks[x] & s for x, s in terms):
                avoid.add(terms)

    it = iter(w)

    def visit(token):
        j = int(token)
        push(j, own)
        t = next(it)
        if t == "!":
            candidates = []
            for line in through[j]:
                terms = tuple((x, allowed(trace[x], ys, own)) for x, ys in line)
                if all(sample[x] & s for x, s in terms):
                    candidates.append(terms)
            assert candidates
            must.add(tuple(candidates))
            children = []
        else:
            children = []
            for i in range(7):
                tok = t if i == 0 else next(it)
                if tok == "-":
                    masks[i] &= ALL ^ room(len(trace[i]) + 1)
                    children.append(-1)
                else:
                    push(i, 1 - own)
                    safe(i)
                    children.append(visit(tok))
                    pop(i)
        pop(j)
        node = (j, tuple(children))
        if node not in nodes:
            nodes[node] = len(nodes)
        return nodes[node]

    if n < 0:
        push(a, 1)
        safe(a)
    rid = visit(next(it))
    assert next(it, None) == None
    for cases in sorted(must, key=lambda c: (len(c), c)):

        def cost(terms):
            v = 1.0
            for x, s in terms:
                v *= (masks[x] & s).bit_count() / masks[x].bit_count()
            return v

        for x, s in max(cases, key=cost):
            masks[x] &= s
    # Pick one witness per possible opposing four. Prefer one that
    # excludes the fewest remaining column values.
    for clause in sorted(avoid, key=lambda c: (len(c), c)):
        if any(not masks[x] & s for x, s in clause):
            continue
        x, s = min(
            ((x, s) for x, s in clause if not sample[x] & s),
            key=lambda v: (masks[v[0]] & v[1]).bit_count() / masks[v[0]].bit_count(),
        )
        masks[x] &= ALL ^ s
    assert all(m & s for m, s in zip(masks, sample))
    return [[intervals(m) for m in masks], rid, a if n < 0 else -1, k > 0]


def intervals(m):
    runs = []
    for c in range(1, 128):
        if m >> (c - 1) & 1:
            if runs and runs[-1][1] == c - 1:
                runs[-1][1] = c
            else:
                runs.append([c, c])
    return runs


def compile_all(h):
    global nodes
    nodes = {}
    rows = getq(f"proof{h}")
    rules = [compile_rule(r) for r in rows]
    print(
        h,
        len(nodes),
        len(rules),
        sum(len(x) for row, *_ in rules for x in row),
        flush=True,
    )
    return dict(strategy=[[j, list(c)] for j, c in nodes], rules=rules)


if __name__ == "__main__":
    for h in range(6):
        put(f"compiled{h}", compile_all(h))
