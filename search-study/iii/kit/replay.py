"""Offline reproduction with the Rust standard library and Python 3.10+."""

import tempfile
import subprocess
import csv
import hashlib
from pathlib import Path


def run(program, *args, data=""):
    return subprocess.run(
        [str(program), *args], input=data, text=True, check=True, capture_output=True
    ).stdout


def planes(line):
    state = [0, 0]
    h = [0] * 7
    for t, x in enumerate(map(int, line)):
        assert 0 <= x < 7 and h[x] < 6
        state[t % 2] |= 1 << (x + 8 * h[x])
        h[x] += 1
    return f"{state[0]:x} {state[1]:x}\n"


def table(name):
    return list(csv.DictReader(Path(name + ".csv").read_text().splitlines()))


if not __debug__:
    raise RuntimeError("Keep assertions enabled")
with tempfile.TemporaryDirectory() as temp:
    d = Path(temp)
    for name in ["discover", "experience", "chain"]:
        subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "-C",
                "codegen-units=1",
                "-O",
                name + ".rs",
                "-o",
                str(d / name),
            ],
            check=True,
        )
    for record in table("episodes"):
        seed = record["seed"]
        lines = Path(seed + ".games").read_text().splitlines()
        allowed = Path(seed + ".selection").read_text().splitlines()
        assert len(lines) == len(allowed) == 2048
        data = "".join(map(planes, lines))
        results = run(d / "discover", "7", "6", data=data).splitlines()
        _, tests, absent = results.pop().split()
        masks = "/".join(
            sorted([row.split()[0] for row in results], key=lambda x: int(x, 16))
        )
        print(seed, tests, "hypotheses", absent, "absent", masks, flush=True)
        indices = [
            (j, s[:i])
            for j, (s, m) in enumerate(zip(lines, allowed, strict=True))
            for i in range(6, len(s) + 1)
            if (int(m, 16) >> i) & 1
        ]
        observed = run(
            d / "experience", data="".join(s + "\n" for j, s in indices)
        ).splitlines()[2::4]
        evidence = []
        for (j, s), row in zip(indices, observed, strict=True):
            h, p, labels, _ = row.split()
            assert (h, p) == ("3", s)
            evidence.append(f"{j} {s} {labels}\n")
        result = run(d / "chain", masks, data="".join(evidence))
        print(result, end="")
        assert (
            hashlib.sha256("".join(evidence).encode()).hexdigest()
            == record["evidence_sha256"]
        )
        (expected,) = [
            r for r in table("geometry-0") if r["seed"] == seed and r["n"] == "2048"
        ]
        assert (tests, absent, masks) == (
            expected["orbits"],
            expected["absent"],
            expected["masks"],
        )
        assert result.splitlines() == [
            " ".join(list(r.values())[1:]) for r in table("fitted") if r["seed"] == seed
        ]
    print("All three histories reproduced.")
