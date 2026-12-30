"""Can different views expose the missing evidence? Retrospective only."""

from journal import out, table, use, binary
from score import Batch, raw
from twins import variants
from rounds import state
from verify_judgement import board
import json
import numpy as np
from collections import Counter, defaultdict


def mapping(i, k):
    y, x = divmod(i, 8)
    if k >= 4:
        x = 7 - x
    for _ in range(k % 4):
        y, x = x, 7 - y
    return 8 * y + x


def main():
    prefix = bytes.fromhex(
        json.loads((use / "results/swings.json").read_text())["better"]["prefix"]
    ) + bytes([48, 49])
    panels = variants(prefix, 10)
    boards = list(panels)
    lab = np.array(
        [
            list(map(int, row.split()))[1::2]
            for row in binary("inspect", 1, raw(boards)).splitlines()
        ]
    )
    demand = np.sign(lab[:, 0] - lab[:, 1])
    twins = [
        list(panels.values()).index(bytes.fromhex(item["path"]))
        for item in json.loads((out / "counterexample.json").read_text())
    ]
    flags = []
    records = []
    for rot in range(8):

        def transform(pos):
            return state({mapping(p, rot): v for p, v in board(pos).items()}, 1)

        d = Batch(1, list(map(transform, boards)))
        idx = np.argsort([mapping(i, rot) for i in [56, 57]])
        assert (d.sizes == 2).all()
        assert np.array_equal(d.moves[:2][idx], [mapping(i, rot) for i in [56, 57]])
        act = d.flags[:, :-1].reshape(len(boards), 2, -1)[:, idx]
        flags.append(act)
        records.append([rot, int((act[twins[0]] != act[twins[1]]).sum())])
    table("views.csv", "transformation differences_in_witness_pair", records)
    # Pure representation upper bounds. No decisions inferred from these groups.
    rows = []
    for name, x in [
        ("original", flags[0]),
        ("pooled", np.sum(flags, axis=0)),
        ("concatenated", np.concatenate(flags, axis=2)),
    ]:
        groups = defaultdict(Counter)
        for i, row in enumerate(x):
            groups[row.tobytes()][int(demand[i])] += 1
        errors = [min(c[-1], c[1]) for c in groups.values()]
        rows.append([name, len(groups), sum(i > 0 for i in errors), sum(errors)])
    table("view_capacity.csv", "flags signatures conflicts unavoidable_errors", rows)


if __name__ == "__main__":
    main()
