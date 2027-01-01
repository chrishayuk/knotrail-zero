"""External geometry audit. Never imported by discovery or move selection."""

from util import programs, table
from transfer import members, induce, getsites, offsets
from games import sizes
from assess import levels


def at(a, n, y, x):
    r, c = divmod(a, n)
    if 0 <= r + y < n and 0 <= c + x < n:
        return a + n * y + x


def shielded(a, n, support):
    # Every first flip requires both immediate neighbours on its axis.
    for y, x in offsets:
        near = {at(a, n, y, x), at(a, n, -y, -x)}
        if None not in near and not support.intersection(near):
            return False
    return True


def reachable(n, sources, clauses):
    hits = set()
    for rule in clauses:
        for a in range(n * n):
            support = set()
            for y, x, v in rule:
                q = at(a, n, y, x)
                if v == "linked-same" and q in sources:
                    support.add(q)
                elif v != "outside" or q is not None:
                    break
            else:
                assert support and shielded(a, n, support)
                hits.add(a)
    return hits


def propagation():
    rows = []
    for n in sizes:
        for k, p in enumerate(programs):
            sites = set(members(getsites(n, induce(p["base"])[0])))
            assert all(shielded(a, n, set()) for a in sites)
            known = sites | reachable(n, sites, p["first"])
            while True:
                after = known | reachable(n, known, p["second"])
                if after == known:
                    break
                known = after
            rows.append([n, k, len(sites), len(known)])
    table("induction.csv", "width model sites overapproximation", rows)


def certify(n, encoded, marks):
    # For a possible first flip by new occupancy at p, the opposite
    # neighbour must exist. Allow a superset of all initial categories.
    patterns = {(y, x): row for y, x, *row in encoded}
    count = 0
    for a in range(n * n):
        for y, x in offsets:
            rear = at(a, n, -y, -x)
            if rear is None:
                continue
            for distance in range(1, n):
                p = at(a, n, y * distance, x * distance)
                if p is None:
                    break
                count += 1
                row = patterns.get((y, x))
                if row is None:
                    return False, count
                for (u, v), allowed in zip(offsets, row, strict=True):
                    q = at(a, n, u, v)
                    if q is None:
                        possible = {0}
                    elif q == p:
                        possible = {1}
                    else:
                        possible = {1, 2, 3}
                        if marks == "links" or (
                            marks == "sites" and q in (0, n - 1, n * (n - 1), n * n - 1)
                        ):
                            if (u, v) != (y, x):
                                possible.add(5)
                                if q != rear:
                                    possible.add(4)
                    if any(not (allowed >> j & 1) for j in possible):
                        return False, count
    return True, count


if __name__ == "__main__":
    propagation()
    rows = []
    for i, model in enumerate(levels()):
        for key, row in model.items():
            for mode, v in row.items():
                valid, checked = certify(8, v, mode)
                rows.append([i, key, mode, int(valid), checked])
                if key == "2048" and mode == "links":
                    assert valid
    table("checks.csv", "model prefix vocabulary sufficient candidates_checked", rows)
    for n in sizes:
        print(n, certify(n, levels()[0]["2048"]["links"], "links"))
