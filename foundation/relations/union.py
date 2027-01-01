"""Root certificates. No inference about uncertified play."""

from base import *
from bindings import Matcher
from cases import execute
from check import signature, win, legal
from collections import Counter
import tempfile, subprocess


def check():
    roots = get("roots")
    oldset = set()
    newset = set()
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "prior.so"
        subprocess.run(
            [
                "clang++",
                "-O3",
                "-fPIC",
                "-shared",
                "-std=c++17",
                parent / "abstract/relations.cpp",
                "-o",
                exe,
            ],
            check=True,
        )
        for h in range(6):
            m = Matcher(earlier(f"joined{h}"), lib=str(exe))
            for i, p in enumerate(roots):
                rows = m(p)[0]
                if rows and rows[0][2] < 0:
                    execute(p, rows[0])
                    oldset.add(i)
            for i, (_, ms, rows) in enumerate(get(f"actions{h}")):
                if any(r[0] < 0 and r[7] & 1 for r in rows):
                    newset.add(i)
    assert newset == set(map(int, get("versus")))
    results = dict(
        prior=len(oldset),
        conditional=len(newset),
        both=len(oldset & newset),
        union=len(oldset | newset),
    )
    for i, (hs, x, n) in get("versus").items():
        if not x or x == "?":
            continue
        assert x.startswith(roots[int(i)])
        assert all(
            j in legal(x[:k]) and (not k or not win(x[:k])) for k, j in enumerate(x)
        )
        assert (win(x) and not (len(x) - len(roots[int(i)])) % 2) or len(x) == 42
        if all(all(v) for v in get("older")[i]):
            assert int(i) not in oldset
    print(results)
    save("union", results)


if __name__ == "__main__":
    check()
