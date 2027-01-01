"""Measure the same 6705 boards at five prefixes of one deterministic search."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

data = Path("search-study/data")
raw = Path("work/crossover/pons.json").read_bytes()
assert (
    sha256(raw).hexdigest()
    == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
)
rows = json.loads(raw)["positions"]
ref = dict(
    x.split()
    for x in Path("results/championship2/positions.txt").read_text().splitlines()
)
assert len(rows) == 6705


def run(m):
    p = data / f"moves-{m}.txt"
    if "audit" not in sys.argv:
        body = subprocess.check_output(
            ["search-study/target/release/search-study", str(m)],
            input="".join(r["moves"] + "\n" for r in rows),
            text=True,
        )
        p.write_text(body)
    acts = list(zip(*p.read_text().splitlines(), strict=True))
    assert len(acts) == 6 and "".join(acts[0]) == ref["iii-direct"]
    if m in (1, 2):
        assert "".join(acts[4]) == ref[["joint-mirror", "iii-guided"][m - 1]]
    base = ref["pooled-3" if m == 1 else "iii-direct"]
    out = []
    for n, moves in zip([1, 10, 30, 100, 1000], acts[1:], strict=True):
        counts = Counter()
        for a, b, row in zip(base, moves, rows, strict=True):
            z = [-1000 if x == -1000 else (x > 0) - (x < 0) for x in row["scores"]]
            assert z[int(a)] != -1000 and z[int(b)] != -1000
            best = max(z)
            counts[z[int(a)] == best, z[int(b)] == best] += 1
        both, gain, lose, neither = [
            counts[x] for x in [(1, 1), (0, 1), (1, 0), (0, 0)]
        ]
        out.append(
            [m, n, both, gain, lose, neither, round(100 * (both + gain) / len(rows), 4)]
        )
    print(out[3], flush=True)
    return out


with ThreadPoolExecutor(3) as pool:
    reports = list(pool.map(run, range(1, 8)))
with (data / "exam.csv").open("w") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(
        "arm simulations both_correct rescued overturned neither_correct guided_pct".split()
    )
    for report in reports:
        writer.writerows(report)
