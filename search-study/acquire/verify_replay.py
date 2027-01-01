"""Rebuild a whole history from the sealed data without consulting a teacher."""

from native import invoke, seed, lab, out, modes
from recheck import extended
from facts import evidence
from offline import run, open_file, first_pass, Pool, segment
from pathlib import Path
import numpy as np
import tempfile
import json


def match(name, data, mode, kind, waves):
    with tempfile.TemporaryDirectory(dir=lab) as folder:
        p = Path(folder)
        inputs = p / "input"
        db = p / "graph.sqlite"
        inputs.write_bytes(data)
        invoke(kind + "init", db, inputs, mode)
        inputs.unlink()
        trace = invoke(kind + "step", db, waves)
        assert trace == (out / (name + ".txt")).read_text(), name
        print("replayed", name, flush=True)


if __name__ == "__main__":
    for i, m in enumerate(modes):
        match(f"native-0-{m}", seed(0), i, "", 12)
    match("persist-0-chain", evidence(0), 2, "facts-", 8)
    match("review-0-chain", extended(0), 2, "facts-", 8)
    data = open_file(0)
    tr, va = [
        Pool(segment(data, data["six"] & m))
        for m in (np.arange(6144) < 4608, np.arange(6144) >= 4608)
    ]
    fitted = run(0, tr, va, "promote", 0, first_pass(tr, va), 4, 768)
    assert (
        json.loads(json.dumps(fitted["bank"]))
        == json.loads((out / "0-0-six-promote.json").read_text())["bank"]
    )
    print("replayed promoted checkpoints", flush=True)
