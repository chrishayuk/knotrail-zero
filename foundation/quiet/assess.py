"""External assessment only. Never imported on the training or play path."""

from pathlib import Path
import os, subprocess, gzip, json
from collections import Counter

home = Path(__file__).resolve().parent
R = home / "results"


def load(n, where=R):
    return json.loads(gzip.decompress((where / f"{n}.gz").read_bytes()))


def save(n, d):
    f = R / f"{n}.gz"
    if f.exists():
        assert load(n) == d
    else:
        f.write_bytes(
            gzip.compress(json.dumps(d, separators=(",", ":")).encode(), mtime=0)
        )


def prior(s):
    return load(s, home.parent / "tactics/results")


def score(roots, out):
    book = os.getenv("DIRECT_BOOK", "../../work/crossover/7x6.book")
    grades = []
    for j in range(0, len(roots), 256):
        qs = ["".join(str(1 + int(x)) for x in p) for p in roots[j : j + 256]]
        f = Path("work/quiet") / f"{out}{j}"
        if not f.exists():
            lines = subprocess.check_output(
                ["work/rc2/pons", "-a", "-w", "-b", book],
                input="\n".join(qs) + "\n",
                text=True,
                timeout=240,
            )
            f.write_text(lines)
        for p, row in zip(qs, f.read_text().splitlines(), strict=True):
            q, *v = row.split()
            assert p == q and len(v) == 7
            grades.append(
                [None if x == "-1000" else (int(x) > 0) - (int(x) < 0) for x in v]
            )
        print(len(grades), flush=True)
    save(out, grades)


if __name__ == "__main__":
    score(prior("roots"), "baseline")
