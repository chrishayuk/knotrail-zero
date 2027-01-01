"""Reopen the graph and check the eight legal score margins without the exporter."""

from shared_v import work, res, table
from train import section, call
from restart import terms
from difference import patterns, diff
from pathlib import Path
import numpy as np
import tempfile
import gzip
import json


def columns(case):
    mine = []
    other = []
    predicted = []
    for x in case["states"]:
        mine.append(sum(1 << i for i, v in enumerate(x) if v in (1, 3)))
        other.append(sum(1 << i for i, v in enumerate(x) if v in (2, 4)))
        predicted.append(sum(1 << i for i, v in enumerate(x) if v > 2))
    payload = b"".join(
        map(
            section,
            [
                np.asarray(mine, "<u8").tobytes(),
                np.asarray(other, "<u8").tobytes(),
                bytes(case["pair"] * 8),
                bytes([2] * 8),
                bytes(16 * 4),
            ],
        )
    )
    return payload, predicted


def check(case):
    k = case["fit"]
    src = f"checkpoint-{k}" if k < 3 else f"pause-{k % 3}"
    with tempfile.TemporaryDirectory(dir=work) as d:
        repo, obs, dst = [Path(d) / name for name in ("state", "inputs", "output")]
        repo.write_bytes(gzip.decompress((res / f"{src}.sqlite.gz").read_bytes()))
        if k < 3:
            call("use-step", repo, "main", 6)
        call("use-menu", repo, "main", "library")
        pin = call("use-step", repo, "main", 6).splitlines()[-1].split()[-1]
        assert terms(repo, "main") == [row[:-1] for row in patterns(k)]
        data, expected = columns(case)
        obs.write_bytes(data)
        call("use-test", repo, "main", obs, dst, "induced")
        records = dst.read_bytes()
        assert (
            len(records) == 128
            and list(map(int, np.frombuffer(records[64:], "<u8"))) == expected
        )
        v = np.frombuffer(records[:64], "<i4").reshape(8, 2)
        y = (v[:, 1] - v[:, 0]).tolist()
        assert y == case["values"] and diff(y) == case["margin"]
        print(k, case["term"], pin, diff(y), flush=True)
        return [k, case["term"], pin, *y, diff(y)]


if __name__ == "__main__":
    archive = json.loads((res / "differences.json").read_text())
    table(
        "graph-cubes.csv",
        "fit term pin p0 p1 p2 p3 p4 p5 p6 p7 mixed",
        [check(x) for x in archive],
    )
