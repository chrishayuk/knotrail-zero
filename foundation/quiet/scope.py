"""Recompute the first ceiling, extend it to fresh positions, verify exclusions."""

from check import *
from audit8 import data, get, prev
import tempfile


def bounds(ps, a, exe, which):
    evidence = "".join(f"{p} {m}\n" for p, m in zip(ps, a, strict=True))
    output = subprocess.check_output([exe], text=True, input=evidence)
    result = []
    for p, line in zip(ps, output.splitlines(), strict=True):
        q, *v = line.split()
        assert q == p and len(v) == 8
        result.append(list(map(int, v)))
    if which == "bounds" or "--record" not in sys.argv:
        assert result == load(which)
    else:
        save(which, result)
    return result


def audit_scope():
    panel = data()
    bad = {
        signature(p)
        for (p, a, y, _, d), rows in zip(panel, zip(*prev("routes")), strict=True)
        if y[a] != 1 == y[d]
        and all(y[x] != 1 == y[z] and y[m] != 1 for x, z, g, m in rows)
    }
    assert len(bad) == 23 and signature(panel[401][0]) in bad
    used = set()
    roots = load("roots")
    moves = [a for a, *_ in load("sample0")]
    old = [a for a, *_ in prior("fresh0")]
    nn = 0
    for h in range(6):
        sources = set()
        for wave in get(f"tape{h}"):
            for p, *_ in wave:
                assert all(signature(p[:i]) not in bad for i in range(8, len(p) + 1))
                used.add(signature(p))
                sources.add(p)
                nn += 1
        assert all(p in sources for p, *_ in load(f"proof{h}"))
        assert [a for a, *_ in load(f"sample{h}")] == moves
        assert [a for a, *_ in load(f"earlier{h}")] == old
    assert not (used | bad) & set(map(signature, roots + load("rep") + load("starts")))
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "ceiling"
        subprocess.run(
            ["clang++", "-O3", "-std=c++17", home / "ceiling.cpp", "-o", exe],
            check=True,
        )
        bounds(prior("roots"), old, exe, "bounds")
        res = bounds(roots, moves, exe, "newbounds")
    mistakes = set()
    scope = set()
    captured = set()
    for i, (a, y, z) in enumerate(zip(moves, load("newgrades"), res, strict=True)):
        top = max(v for v in y if v != None)
        if z[-2] >= 0:
            assert y[z[-2]] == 1
        if z[-1] >= 0:
            assert y[a] == -1
        if top != y[a]:
            mistakes.add(i)
            if z[-2] >= 0 or z[-1] >= 0:
                scope.add(i)
    for h in range(6):
        g = load(f"compiled{h}")
        for i, (a, v, hits) in enumerate(load(f"sample{h}")):
            if i in mistakes and any(
                g["rules"][k][2] in (-1, 6 - a if r else a) for k, r in hits
            ):
                captured.add(i)
    assert captured <= scope
    return dict(
        taught=nn,
        distinct=len(used),
        excluded=len(bad),
        errors=len(mistakes),
        opportunity=len(scope),
        captured=sorted(captured),
    )


if __name__ == "__main__":
    out = audit_scope()
    print(out)
    if "--record" in sys.argv:
        save("scope", out)
    else:
        assert load("scope") == out
