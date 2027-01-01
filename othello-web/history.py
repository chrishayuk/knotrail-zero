"""Recount historical matches and reproduce opening-paired intervals."""

from collections import Counter, defaultdict
import gzip
import json
import math
import statistics
from pathlib import Path

p = Path(__file__).resolve().parent
rows = json.loads((p / "v1/data/benchmarks.json").read_text())["matches"]
games = json.loads(gzip.decompress((p / "evidence/paths.json.gz").read_bytes()))
panels = defaultdict(dict)
for player, seed, seat, skip, path, opp, z, kind, i in games:
    panel = panels[player, kind, opp]
    assert seat in (0, 1) and z in range(3) and (i, seat) not in panel
    assert (
        seed
        == (
            883000 + 2 * ((i // 128) * 256 + i % 128)
            if kind == "course"
            else 8000 + 2 * i
            if kind == "repeat"
            else 700000 + 2 * i
        )
        + seat
    )
    panel[i, seat] = z, path[: 2 * skip]
for r in rows:
    panel = panels.pop((r["player"], r["format"], r["opponent"]))
    n = r["games"] // 2
    assert 2 * n == len(panel)
    c = Counter(z for z, prefix in panel.values())
    assert [c[2], c[1], c[0]] == [r[k] for k in ("wins", "draws", "losses")]
    pairs = []
    for i in range(n):
        assert panel[i, 0][1] == panel[i, 1][1]
        pairs.append((panel[i, 0][0] + panel[i, 1][0]) / 4)
    avg = statistics.mean(pairs)
    err = (
        1.96 * statistics.stdev(pairs) / math.sqrt(n)
        if n >= 24 and len(set(pairs)) > 1
        else math.sqrt(math.log(40) / (2 * n))
    )
    assert [round(100 * v, 3) for v in (avg, max(0, avg - err), min(1, avg + err))] == [
        r[k] for k in ("pct", "low", "high")
    ]
assert not panels
print(len(games), "matches", len(rows), "historical rows")
