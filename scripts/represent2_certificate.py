"""Retrospective sufficient-condition check. Never imported by fitting code."""

import json
from itertools import product, combinations
from pathlib import Path
from represent2_replay import geometry, histogram
from represent2_depth import root
from represent_models import check
from represent2_scores import table


def paths():
    # Definition in ordinary game coordinates, independent of the inferred bitmasks.
    fields = [(x, y) for x in range(7) for y in range(6)]
    result = set()
    for points in combinations(fields, 4):
        (x, y), (z, w), *_ = points
        dx, dy = z - x, w - y
        if max(abs(dx), abs(dy)) == 1 and all(
            (x + i * dx, y + i * dy) == p for i, p in enumerate(points)
        ):
            result.add(tuple(sorted(7 * b + a for a, b in points)))
    assert len(result) == 69
    return result


def decode(field, kind):
    # Eligibility for the two nominated dictionaries, one four-cell family.
    p = field - 2 * 7 * 7
    if p < 0:
        return None
    t, k = divmod(p, 11 if kind == "mixed" else 9)
    if k != 4 or t >= len(histogram(4)):
        return None
    return histogram(4)[t]


def safe_rules(kind, predicates):
    if not predicates:
        return "unchanged"
    if len(predicates) > 2 or kind not in ("mixed", "spread"):
        return "unclassified"
    # Every accepted predicate selects positive counts and only positive counts.
    required = [(3, 0, 1), (0, 3, 1)]
    for i, (identity, mask) in enumerate(predicates):
        if mask != 14 or decode(identity, kind) != required[i]:
            return "unclassified"
    return ("finish", "finish_then_prevent")[len(predicates) - 1]


def inspect(spec):
    with Path(spec[0]).open("rb") as f:
        header, kind, n, _ = f.readline().decode().split()
        assert header == "ZeroRelationsDiagnostic1"
        geometry_bytes = f.read(8 * int(n))
    rules = (
        [tuple(map(int, s.split())) for s in Path(spec[2]).read_text().splitlines()]
        if len(spec) > 2
        else []
    )
    found = [tuple(t) for t in geometry(geometry_bytes)]
    if set(found) != paths():
        return [kind, len(found), len(rules), "unclassified"]
    return [kind, len(found), len(rules), safe_rules(kind, rules)]


def check_cases():
    # Every possible local occupancy with one distinguished landing cell.
    # Count 0 for another empty cell, 1 for a legal empty cell, 2 and 3 for pieces.
    tested = 0
    cells = paths()
    for path in cells:
        for j in path:
            for group in product(range(4), repeat=3):
                b = (group.count(2), group.count(3), group.count(1) + 1)
                for p in (2, 3):
                    hits = b == ((3, 0, 1) if p == 2 else (0, 3, 1))
                    assert hits == all(x == p for x in group)
                tested += 1
    # A move in a different column leaves the same physical reply accessible,
    # and none of the opponent's three pieces can have changed.
    checks = 0
    for h in product(range(7), repeat=2):
        if max(h) == 6:
            continue
        for a, b in combinations(range(7), 2):
            for x, y in [(a, b), (b, a)]:
                height = {x: h[0], y: h[1]}
                reply = (y, height[y])
                height[x] += 1
                assert (y, height[y]) == reply
                checks += 1
    return tested, checks


def run():
    check(root / "players.sha256")
    check(root / "horizon.sha256")
    check(root / "coverage.sha256")
    spec = json.loads((root / "roster.json").read_text())["spec"]
    roster = {
        k: spec[k] for k in ("primary", "runner", "rule", "self-307051", "self-307052")
    }
    roster.update(json.loads((root / "horizon.json").read_text()))
    roster.update(
        {
            k: v
            for k, v in json.loads((root / "coverage.json").read_text()).items()
            if len(v) > 2
        }
    )
    rows = [[k, *inspect(v)] for k, v in roster.items()]
    print("audit", check_cases(), flush=True)
    assert rows[0][-1] == "finish_then_prevent"
    table("certificate", "model dictionary placements predicates class", rows)


if __name__ == "__main__":
    run()
