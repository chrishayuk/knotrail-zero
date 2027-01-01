"""Evidence and cross-implementation checks. Does not fit models or play matches."""

import csv
import gzip
import json
from collections import Counter
from util import out
from games import evaluate, load, replay
from loop import closure
from assess import levels
from wider import infer_bits
from transfer import members
from seven import candidates


def rows(name):
    with (out / name).open() as f:
        return list(csv.DictReader(f))


def main():
    assert __debug__
    assert closure(1, lambda m: ((m << 1) | (m >> 1)) & 15, 15) == [1, 3, 7, 15]
    assert closure(0, lambda m: m, 63) == [0]
    for w, h in [(7, 4), (8, 7)]:
        for m in candidates(w, h):
            cells = [divmod(i, 8) for i in members(m)]
            assert (
                len({(r - y, c - x) for (y, x), (r, c) in zip(cells, cells[1:])}) == 1
            )
            assert all(x < w and y < h for y, x in cells)
    data = rows("transfer.csv")
    assert not any(
        int(r["refuted"])
        for r in data
        if r["sites"] != "literal" and r["mode"] != "blind"
    )
    assert len(data) == 360
    assert (
        sum(
            int(r[k])
            for r in rows("missing.csv")
            for k in ("first", "later", "unresolved")
        )
        == 2881
    )
    assert all(
        int(r["refuted"]) == int(r["lost"]) == 0
        for r in rows("diagnostic.csv")
        if r["input"] == "links"
    )
    for r in rows("selected.csv"):
        if r["arm"] == "empty_start":
            assert r["unequal_to_full"] == "0"
    models = [m["2048"]["links"] for m in levels()]
    assert models[0] == models[1] == models[2]
    seen = set()
    for p in load(20)["random"] + json.loads(
        gzip.decompress((out / "extra20.gz").read_bytes())
    ):
        b, s = replay(20, p)
        seen.add((s, tuple(sorted(b.items()))))
    assert len(seen) == 256
    rec = json.loads((out / "deepest.json").read_text())
    b, stats, bad = evaluate(20, rec["moves"])
    assert rec["nodes"] == stats[0] and rec["terminals"] == stats[2]
    assert rec["refutations"] == {str(k): v for k, v in bad.items()}
    seq = infer_bits(b, 20, models[0])
    edges = json.loads((out / "dependencies.json").read_text())
    q = next(members(seq[-1] & ~seq[-2]))
    for step in reversed(range(2, len(seq))):
        predecessor = edges[str(q)][0]
        mask = seq[step - 1] ^ (1 << predecessor)
        assert not (infer_bits(b, 20, models[0], mask, 1)[-1] >> q & 1)
        assert rec["layer"][predecessor] == step - 1
        q = predecessor
    assert q == 0
    totals = Counter()
    for row in rows("exposure.csv"):
        totals.update({k: int(v) for k, v in row.items() if k != "max_empty"})
    print(totals)
    print(
        "Verified all 23 single-step removals and 256 distinct 20 by 20 random boards."
    )


if __name__ == "__main__":
    main()
