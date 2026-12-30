"""Replay private retention measurements, check the seal and all proposal decisions."""

import json
import gzip
import numpy as np
from offline import Pool, open_file, arms
from common_acq import table, out, sha
from program import evaluate, segment
from native import modes, parse, invoke
import tempfile
from pathlib import Path


def data(k):
    b = open_file(k)
    seen = 0
    i = 0
    for row in gzip.open(out / f"lessons-{k}.gz", "rt"):
        path, top, *record = row.split()
        v = list(map(int, record))
        moves, visits = v[:-2:2], v[1:-2:2]
        j = i + len(moves)
        assert int(top) == moves[b["x"][i:j, 7].argmax()]
        assert moves == b["m"][i:j].tolist()
        assert visits == b["count"][i:j].tolist() and sum(visits) == 99
        assert v[-1] == 100 and v[-2] in moves
        assert (b["r"][i:j] == seen).all()
        assert b["six"][seen] == (sum(m < 64 for m in bytes.fromhex(path)) == 54)
        i = j
        seen += 1
    assert i == len(b["m"]) and seen == 6144
    assert np.array_equal(b["f"][:, 262], b["x"][:, 7])
    return b


def verify_private(k, phase, b):
    tr, va = [
        Pool(segment(b, (b["six"] == (phase == "six")) & mask))
        for mask in (np.arange(6144) < 4608, np.arange(6144) >= 4608)
    ]
    head = None
    for arm in arms:
        obj = json.loads((out / f"0-{k}-{phase}-{arm}.json").read_text())
        bank = obj["bank"]
        if head is None:
            head = bank[0]
        assert bank[0] == head and len(bank) == 13
        initial = tr.quality(evaluate(tr.b, head)) == tr.maximum
        prev = initial
        ever = initial
        before = va.quality(evaluate(va.b, head))
        for i, (p, log) in enumerate(zip(bank[1:], obj["log"], strict=True), start=1):
            levels = [0] * 263
            for a, c, neg, w, d in p["terms"]:
                assert d == (0 if c < 0 else max(levels[a], levels[c]) + 1)
                levels.append(d)
            assert arm != "flat" or max(levels) <= 1
            assert arm != "atomic" or max(levels) == 0
            hit = tr.quality(evaluate(tr.b, p)) == tr.maximum
            after = va.quality(evaluate(va.b, p))
            delta = after.sum() - before.sum()
            assert delta >= -1e-8 and abs(delta - log["gain"]) < 1e-7
            assert (p != bank[i - 1]) == log["accepted"]
            assert log["resolved"] == (hit & ~initial).sum()
            assert log["first"] == (hit & ~ever).sum()
            assert log["recovered"] == (hit & ~prev & ever).sum()
            assert log["lost"] == (prev & ~hit).sum()
            yield [
                k,
                phase,
                arm,
                i,
                log["trials"],
                int(log["accepted"]),
                log["seconds"],
                len(p["terms"]),
                max(levels),
                sum(x > 1 for x in levels),
                log["initially_missed"],
                log["resolved"],
                log["first"],
                log["recovered"],
                log["lost"],
                int((after == va.maximum).sum()),
                round(float(delta), 5),
            ]
            prev, ever, before = hit, ever | hit, after


def validate_graph(k, mode):
    text = (out / f"native-{k}-{mode}.txt").read_text()
    with tempfile.TemporaryDirectory() as d:
        cold = Path(d) / "state.sqlite"
        cold.write_bytes(
            gzip.decompress((out / f"native-{k}-{mode}.sqlite.gz").read_bytes())
        )
        rows = invoke("history", cold).splitlines()
        expected = [
            ("trial " + " ".join(r.split()[1:8])) if r.startswith("offer") else r
            for r in text.splitlines()
        ]
        assert sorted(rows) == sorted(expected), (k, mode)
    retained = parse(text)
    assert len(retained) == 13
    proposals = []
    for line in text.splitlines():
        kind, t, j, *args = line.split()
        t, j = int(t), int(j)
        if kind == "offer":
            assert len(proposals) == j
            proposals.append(list(map(int, args)))
        else:
            assert len(args[0]) == 64
            score = [
                p[-3] if mode not in ("safe", "protect") or not p[-1] else 0
                for p in proposals
            ]
            win = max([0, *score])
            assert j == (score.index(win) if win > 0 else 99)
            if j != 99:
                assert retained[t + 1][-1] == proposals[j]
            yield [k, mode, t + 1, len(proposals), j, win, args[0]]
            proposals = []


if __name__ == "__main__":
    for name, d in json.loads((out / "seal.json").read_text()).items():
        assert sha(out / name) == d
    rows = []
    for k in range(3):
        b = data(k)
        for phase in ("six", "early"):
            rows.extend(verify_private(k, phase, b))
    table(
        "practice.csv",
        "fit phase arm wave offers accepted cpu terms depth nested missed resolved first recovery lost validation_hits gain",
        rows,
    )
    table(
        "branches.csv",
        "fit mode wave candidates selected objective pin",
        [row for k in range(3) for m in modes for row in validate_graph(k, m)],
    )
    print("sealed visits, private traces and candidate qualification verified")
