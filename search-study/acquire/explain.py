"""Retrospective comparison against historic cases, strictly after model freeze."""

from holdout import eligible, matrix, native_scores, twin
from common_acq import out, table
from games import replay
from rounds import state
from program import pick, evaluate
from native import modes
import numpy as np
import csv
import json


def diagnose():
    eligible()
    history = list(csv.DictReader((twin.out / "ot-exam.csv").open()))
    boards = [
        state(*replay(8, [-1 if m == 64 else m for m in bytes.fromhex(r["path"])]))
        for r in history
    ]
    b = matrix(boards, 0)
    ds = [list(map(int, r["exact"].split())) for r in history]
    values = [dict(zip(v[::2], v[1::2], strict=True)) for v in ds]
    previous = np.array([int(r["hitDirect"]) for r in history], bool)
    challenge = ~previous & np.array([int(r["hitGuided"]) for r in history], bool)
    assert (previous.sum(), challenge.sum()) == (903, 106)
    inputs = np.array([r["Direct"] for r in history], int)
    assert np.array_equal(inputs, b["m"][pick(b["r"], b["x"][:, 7])])
    summary = []
    for name in [
        "promote",
        "flat",
        "uniform",
        "discard",
        "atomic",
        *["native-" + m for m in modes],
    ]:
        if name.startswith("native-"):
            steps = native_scores(0, name[7:], b)[0]
        else:
            steps = [
                evaluate(b, p)
                for p in json.loads((out / f"0-0-six-{name}.json").read_text())["bank"]
            ]
        for t, z in enumerate(steps):
            moves = b["m"][pick(b["r"], z)]
            right = np.array(
                [v[m] == max(v.values()) for m, v in zip(moves, values, strict=True)]
            )
            summary.append(
                [
                    name,
                    t,
                    int((right & challenge).sum()),
                    int((previous & ~right).sum()),
                    int((~previous & ~challenge & right).sum()),
                    int(right.sum()),
                ]
            )
    table(
        "historic.csv",
        "arm step repaired_of_106 spoiled_of_903 repaired_other total",
        summary,
    )


if __name__ == "__main__":
    diagnose()
