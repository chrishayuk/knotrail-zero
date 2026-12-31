"""Assessment only. Check all retained plans on newly identified opportunities.
This bypasses the guards and uses grades. Never call during acquisition or play.
"""

from check import *
from play import file, recognise, index_program


def audit_coverage():
    ps = load("roots")
    pivots = {}
    for i, ((a, *_), y, b) in enumerate(
        zip(load("sample0"), load("newgrades"), load("newbounds"), strict=True)
    ):
        if y[a] < max(v for v in y if v is not None) and max(b[-2:]) >= 0:
            pivots[i] = (ps[i], a, y)
    results = {str(i): [] for i in pivots}
    for h in range(6):
        g = load(f"compiled{h}")
        ix = index_program(g)
        for i, (p, a, y) in pivots.items():
            matched = recognise(ix, p)
            for k, (_, node, d, _) in enumerate(g["rules"]):
                for r in (False, True):
                    if d < 0:
                        if y[file(g["strategy"][node][0], r)] != 1:
                            continue
                    elif file(d, r) != a or y[a] != -1:
                        continue
                    # A reply which was unavailable at training but is legal
                    # now has no continuation and fails. Earlier wins may stop.
                    try:
                        plays, leaves = replay(g, k, r, p)
                    except AssertionError:
                        assert (k, r) not in matched
                        continue
                    results[str(i)].append(
                        [h, k, r, (k, r) in matched, d < 0, sum(leaves.values())]
                    )
    return results


if __name__ == "__main__":
    assert __debug__
    d = audit_coverage()
    counts = Counter()
    for i, rows in d.items():
        counts["opportunity"] += 1
        counts["valid"] += bool(rows)
        counts["guard"] += any(r[3] for r in rows)
        counts["positive"] += any(r[4] for r in rows)
        counts["negative"] += any(not r[4] for r in rows)
    print(counts)
    if "--record" in sys.argv:
        save("coverage", d)
    else:
        assert d == load("coverage")
