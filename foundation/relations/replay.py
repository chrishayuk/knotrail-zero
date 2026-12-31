"""Portable replay of admitted bindings, activation evidence and the two witnesses."""

from base import *
from check import legal, win, signature
from link import Join
from shared import make, assess
import tempfile, subprocess, contextlib
from collections import Counter


def proof(p, leaves):
    assert len(leaves) == len(set(leaves))

    def walk(q):
        pos = p + q
        if q and win(pos):
            assert len(q) % 2 and q in leaves
            return 1
        offered = set(x[len(q)] for x in leaves if x.startswith(q) and len(x) > len(q))
        assert offered and offered <= set(legal(pos))
        if len(q) % 2:
            assert offered == set(legal(pos))
        else:
            assert len(offered) == 1
        return sum(walk(q + j) for j in offered)

    assert walk("") == len(leaves)


def inspect():
    for i in [3289, 4871]:
        item = get(f"witness{i}")
        p = item["p"]
        w = item["live"]
        fail = item["fail"]
        assert p == get("roots")[i] and fail.startswith(p + str(item["a"]))
        assert all(
            j in legal(fail[:k]) and (k == 0 or not win(fail[:k]))
            for k, j in enumerate(fail)
        )
        assert (len(fail) == 42 and not win(fail)) or (
            win(fail) and (len(fail) - len(p)) % 2 == 0
        )
        proof(p, w[-1])
        for k, r in item["cuts"].items():
            x = r["off"]
            if x[-1]:
                proof(p, x[-1])
            else:
                assert x == [item["a"], [], []]
        if i == 3289:
            assert all(item["cuts"][str(j)]["off"] == [4, [], []] for j in [0, 1, 3])
            assert item["cuts"]["16"]["off"] == w
            assert all(all(v) for v in get("older")[str(i)])
            bank = get("bank3")
            assert not set.intersection(
                *[{x[0] for x in bank[j][2]} for j in (0, 1, 3)]
            )
        else:
            assert w[0] == item["a"]
        print(i, Counter(map(len, w[-1])))


def validate():
    with tempfile.TemporaryDirectory() as td:
        lib = Path(td) / "work/relations/join.lib"
        lib.parent.mkdir(parents=True)
        subprocess.run(
            [
                "clang++",
                "-shared",
                "-fPIC",
                "-O3",
                "-std=c++17",
                here / "join.cpp",
                "-o",
                lib,
            ],
            check=True,
        )
        with contextlib.chdir(td):
            for h in range(6):
                g = dict(
                    clauses=earlier("learn")["clauses"],
                    rules=get(f"bank{h}"),
                    edges=get(f"graph{h}")["edges"],
                )
                matcher = Join(g)
                for p, (a, m, rows) in zip(
                    get("roots"), get(f"actions{h}"), strict=True
                ):
                    assert matcher(p, a) == rows

    for name, parts in make():
        r = get(name)
        assert assess(parts, r["graph"]) == r["assessment"]
    inspect()


if __name__ == "__main__":
    validate()
