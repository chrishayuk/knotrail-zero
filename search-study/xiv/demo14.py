"""Build the reveal from every consequential disagreement between the two judges."""

from pathlib import Path
import json, gzip

root = Path(__file__).resolve().parent
out = root / "results"
rows = []
for key in sorted(json.loads((out / "extra.json").read_text())):
    d = json.loads(gzip.decompress((out / f"extra-{key}.gz").read_bytes()))["challenge"]
    for j, ((a, b, _), r, t) in enumerate(
        zip(d["rows"], d["proof"], d["trace"], strict=True)
    ):
        if r[8][1] == r[9][1]:
            continue
        board = "".join(
            "x" if (a >> i) & 1 else "o" if (b >> i) & 1 else "."
            for i in range(48)
            if i % 8 < 7
        )
        assert r[8][0] != r[9][0]
        rows.append(
            [key, j, board, r[1][:2], r[2][:2], *[round(v, 9) for v in t[2][7:9]]]
        )
assert all((x[5] > 0) != (x[6] > 0) for x in rows)
print(len(rows), "consequential disagreements")
(root / "Unseen.html").write_text(
    (root / "Unseen.template")
    .read_text()
    .replace("@@QUOTAS@@", (out / "allocation.json").read_text())
    .replace("@@ROWS@@", json.dumps(rows, separators=(",", ":")))
)
