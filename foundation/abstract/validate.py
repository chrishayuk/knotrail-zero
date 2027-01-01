"""Reproduce grant activations without the Zero policy, database or fitter."""

from archive import *
import subprocess, tempfile, statistics, time
from bindings import Matcher
from control import count, offers
from cases import execute


def validate():
    elapsed = []
    with tempfile.TemporaryDirectory() as td:
        so = Path(td) / "roles.so"
        subprocess.run(
            [
                "clang++",
                "-shared",
                "-std=c++17",
                "-O3",
                "-fPIC",
                here / "relations.cpp",
                "-o",
                so,
            ],
            check=True,
        )
        ps = read("roots")
        for h in range(6):
            g = read(f"joined{h}")
            m = Matcher(g, lib=so)
            t = time.process_time_ns()
            grants = [m(p) for p in ps]
            us = (time.process_time_ns() - t) / len(ps) / 1000
            elapsed.append([len(m.rows), round(us, 3)])
            rows = read(f"actions{h}")
            for i, ((a, v, y), native) in enumerate(zip(rows, grants, strict=True)):
                assert (
                    y == [[list(r) for r in arm] for arm in native]
                    if y
                    else not any(native)
                )
                if native[0] and native[0][0][2] == -1:
                    row = native[0][0]
                    assert row[3] == v[0]
            print(h, len(m.rows), round(us, 2), flush=True)
        offers(so)
        print(count(read("abstract_grades")))
    if "--record" in sys.argv:
        record("cost", elapsed)


if __name__ == "__main__":
    validate()
