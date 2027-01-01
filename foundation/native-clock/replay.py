"""Freeze completed rows without changing the original runner. Recompute the paired ladder."""

import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

out = Path(__file__).parent
dest = out / "records.gz"
archive = Path("work/long")
stamp = hashlib.sha256((out / "inputs.sha256").read_bytes()).hexdigest()
if "--collect" in sys.argv:
    assert not dest.exists()
    for line in (out / "inputs.sha256").read_text().splitlines():
        digest, name = line.split()
        assert digest == hashlib.sha256((archive / name).read_bytes()).hexdigest()
    bundle = dict(
        roots=(archive / "starts.txt").read_text(),
        rows=[
            json.loads(p.read_text())
            for p in sorted((archive / "pairs").glob("*.json"))
        ],
    )
    dest.write_bytes(
        gzip.compress(json.dumps(bundle, separators=(",", ":")).encode(), mtime=0)
    )
    (out / "results.json").write_text(
        json.dumps(json.loads((archive / "results.json").read_text()), indent=2) + "\n"
    )
data = json.loads(gzip.decompress(dest.read_bytes()))
assert (
    hashlib.sha256(data["roots"].encode()).hexdigest()
    == (out / "inputs.sha256").read_text().split()[0]
)
roots = data["roots"].splitlines()
rows = {(i, t, r): p for s, i, t, r, p in data["rows"] if s == stamp}
assert len(rows) == len(data["rows"]) == 4096
paths = []


def check(scores, want):
    y = statistics.mean(scores)
    e = 1.96 * statistics.stdev(scores) / math.sqrt(len(scores))
    assert all(abs(a - b) < 1e-8 for a, b in zip((y, y - e, y + e), want))


results = json.loads((out / "results.json").read_text())
for t in (100, 250, 500, 1000):
    block = results[str(t)]
    players = []
    for role in ("guided", "uct"):
        signed = []
        work = [[], []]
        for i in range(512):
            pair = rows[i, t, role]
            assert len(pair) == 2
            for side, (path, v, log) in enumerate(pair):
                assert path.startswith(roots[i]) and len(log) == len(path) - 6
                paths.append((path, v * (-1) ** side))
                signed.append(v)
                for j, (n, cpu) in enumerate(log):
                    assert n >= 1 and math.isfinite(cpu) and cpu > 0
                    work[(j % 2) ^ side].append((n, cpu))
        assert [signed.count(z) for z in (1, 0, -1)] == block[role]["wdl"]
        assert [[statistics.mean(c) for c in zip(*a)] for a in work] == block[role][
            "mean_sims_us"
        ]
        players.append([50 + 25 * (a + b) for a, b in zip(signed[::2], signed[1::2])])
        check(players[-1], block[role]["score_95"])
    check([a - b for a, b in zip(*players)], block["guided_minus_uct_95"])
with tempfile.TemporaryDirectory() as td:
    exe = Path(td) / "audit"
    subprocess.run(
        ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
        check=True,
    )
    values = subprocess.check_output(
        [exe], input="".join("c " + p + "\n" for p, v in paths), text=True
    )
    assert list(map(int, values.split())) == [v for p, v in paths]
print(len(paths), "games verified")
