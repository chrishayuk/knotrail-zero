"""Measure actual depth on 8x8 and export the deepest larger-board trace."""

from collections import Counter
import gzip
import json
from util import out, table, save
from mine import observations
from games import evaluate
from wider import infer_bits
from assess import levels
from transfer import coords, bit


def main():
    rules = levels()[0]["2048"]["links"]
    rows = []
    for seed in range(674501, 674504):
        counts = Counter(
            len(infer_bits(b, 8, rules)) - 1
            for sample in observations(seed)
            for b, _ in sample
        )
        print(seed, sum(counts.values()), max(counts), flush=True)
        rows.extend([seed, d, v] for d, v in sorted(counts.items()))
    table("depth.csv", "seed rounds boards", rows)
    choices = []
    for j, path in enumerate(
        json.loads(gzip.decompress((out / "extra20.gz").read_bytes()))
    ):
        b, stats, changed = evaluate(20, path)
        series = infer_bits(b, 20, rules)
        births = [
            next((k for k, v in enumerate(series) if v >> a & 1), -1)
            for a in range(400)
        ]
        assert not series[-1] & bit(changed)
        choices.append(
            dict(
                index=j,
                moves=path,
                board=[b.get(i, 0) for i in range(400)],
                layer=births,
                refutations=changed,
                nodes=stats[0],
                terminals=stats[2],
                last=coords(series[-1] & ~series[-2], 20),
            )
        )
    best = max(choices, key=lambda row: max(row["layer"]))
    save("deepest.json", json.dumps(best, separators=(",", ":")) + "\n")
    print(best["index"], best["last"], best["terminals"], max(best["layer"]))


if __name__ == "__main__":
    main()
