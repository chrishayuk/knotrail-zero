"""Build a self-contained local exhibit from the original private branch."""

import csv
import json
import tempfile
import gzip
from pathlib import Path
from shared_v import prev, work, load, study, run, graph, store
from games import replay
import numpy as np


def coords(m):
    return "pass" if m < 0 else chr(65 + m % 8) + str(m // 8 + 1)


def position(path):
    b, s = replay(8, path)
    return "".join({1: "x", -1: "o", 0: "."}[b.get(i, 0)] for i in range(64)), s


def points(m):
    return [j for j in range(64) if int(m) >> j & 1]


def generate():
    pins = next(csv.DictReader((prev / "restore.csv").open()))
    rows = []
    xy = []
    for family in range(2):
        for i, (record, truth, stats, counter) in enumerate(
            load(prev / f"challenge-{family}.gz")
        ):
            p = [m if m < 64 else -1 for m in bytes.fromhex(record)]
            board, s = replay(8, p)
            xy.append(
                tuple(sum(1 << m for m, x in board.items() if x == c) for c in (1, -1))
            )
            rows.append((family, i, truth, p, counter, stats))
    with tempfile.TemporaryDirectory(dir=work) as d:
        base = Path(d)
        repo = base / "graph"
        repo.write_bytes(
            gzip.decompress((prev / "persist-0-chain.sqlite.gz").read_bytes())
        )
        assert run("facts-revise", repo, 305, 1).split() == [
            pins[h] for h in ("original", "trial", "amended", "restored")
        ]
        (base / "input").write_bytes(np.array(xy, dtype="<u8").T.tobytes())
        run("facts-read", repo, base / "input", base / "output")
        before, edit, restore = np.fromfile(base / "output", dtype="<u8").reshape(3, -1)
        assert np.array_equal(before, restore)
    first = graph(xy, "persist-0-chain")
    last = graph(xy)
    assert np.array_equal(first[-1], before) and np.array_equal(last[-1], edit)
    records = []
    for j, (family, i, truth, p, counter, stats) in enumerate(rows):
        a, b = int(before[j]), int(edit[j])
        assert not b & ~a and not b & ~truth
        for cell in points(a ^ b):
            good = bool(truth >> cell & 1)
            line = counter.get(str(cell), [])
            assert good == (not line)
            states = []
            for step in range(len(line) + 1):
                board, side = position(p + line[:step])
                states.append([board, side])
            if line:
                assert states[0][0][cell] != states[-1][0][cell]
            records.append(
                dict(
                    family=family,
                    id=i,
                    cell=cell,
                    square=coords(cell),
                    good=good,
                    states=states,
                    line=list(map(coords, line)),
                    left=list(map(points, first[:, j])),
                    right=list(map(points, last[:, j])),
                    truth=points(truth),
                    stats=stats,
                    opening=list(map(coords, p)),
                )
            )
    records.sort(key=lambda r: (r["good"], len(r["line"]), r["family"], r["id"]))
    assert len(records) == 16 and sum(r["good"] for r in records) == 6
    data = dict(rows=records, pins=pins)
    store("edit.json", json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")
    print([(r["family"], r["id"], r["square"], r["line"]) for r in records], flush=True)
    if (study / "exhibit.in").exists():
        (study / "node305.html").write_text(
            (study / "exhibit.in").read_text().replace("__EVIDENCE__", json.dumps(data))
        )


if __name__ == "__main__":
    generate()
