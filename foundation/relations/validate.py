from base import *
from collections import defaultdict, Counter
from functools import reduce
from operator import or_
import subprocess, tempfile
from check import signature
from audit8 import data, prev, get as tape


def disjoint():
    panel = data()
    bad = {
        signature(p)
        for (p, a, y, _, d), rows in zip(panel, zip(*prev("routes")), strict=True)
        if y[a] != 1 == y[d]
        and all(y[x] != 1 == y[z] and y[m] != 1 for x, z, g, m in rows)
    }
    assert len(bad) == 23 and signature(panel[401][0]) in bad
    used = {signature(p) for p, *_ in panel}
    used.update(
        map(
            signature,
            old("roots")
            + old("starts")
            + old("rep")
            + earlier("roots")
            + earlier("starts"),
        )
    )
    origins = set()
    for h in range(6):
        for rows in [old(f"proof{h}"), *tape(f"tape{h}")]:
            for p, *_ in rows:
                u = signature(p)
                assert u not in bad
                used.add(u)
                origins.add(signature(p[:6]))
    for kind in ["roots", "starts"]:
        cohort = get(kind)
        assert len(set(map(signature, cohort))) == len(cohort)
        overlap = set(map(signature, cohort)) & used
        print(
            kind,
            len(overlap),
            "position overlap",
            sum(signature(p[:6]) in origins for p in cohort),
            "shared prefixes",
        )
        assert not overlap
        used.update(map(signature, cohort))


def verify():
    lines = set()

    def add(p, rows):
        claims = defaultdict(list)
        for d, a, b, t, c, i, m, f, e, n in rows:
            lines.add(f"{p} {d} {a} {b} {t} {c} {m} {e} {n}\n")
            for k in range(5):
                if f >> k & 1:
                    claims[d, a, k, e, n].append(m)
        for (*_, need), v in claims.items():
            assert reduce(or_, v) == need

    for h in range(6):
        for p, (a, m, rows) in zip(get("roots"), get(f"actions{h}"), strict=True):
            if rows:
                add(p, rows)
        for mode, gs in enumerate(get(f"games{h}")):
            for p, pair in zip(get("starts"), gs, strict=True):
                for seat, (s, y, log) in enumerate(pair):
                    for j, (a, t) in zip(range(seat, len(s), 2), log, strict=True):
                        if isinstance(t, list) and isinstance(t[0], list):
                            assert int(s[j]) == t[0][1]
                            add(p + s[:j], [[*r[:7], 1 << mode, *r[8:]] for r in t])
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "ref"
        subprocess.run(
            ["clang++", "-O3", "-std=c++17", here / "referee.cpp", "-o", exe],
            check=True,
        )
        counts = list(
            map(
                int,
                subprocess.check_output(
                    [exe], input="".join(sorted(lines)), text=True
                ).split(),
            )
        )
        assert len(lines) == counts[0]
        print("branches, leaves", counts)
        save("verified", counts)


if __name__ == "__main__":
    disjoint()
    verify()
