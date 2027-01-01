"""External capacity diagnostic. Re-use the same base masks at other origins."""

from journal import out, use, table, binary
from score import raw
from verify_judgement import board
from portable import parent, codes
from twins import variants
import json
import numpy as np
from collections import Counter, defaultdict


def main():
    prefix = bytes.fromhex(
        json.loads((use / "results/swings.json").read_text())["better"]["prefix"]
    ) + bytes([48, 49])
    paths = variants(prefix, 10)
    boards = list(paths)
    lab = np.array(
        [
            list(map(int, row.split()))[1::2]
            for row in binary("inspect", 1, raw(boards)).splitlines()
        ]
    )
    demand = np.sign(lab[:, 0] - lab[:, 1])
    a, b = [
        list(paths.values()).index(bytes.fromhex(item["path"]))
        for item in json.loads((out / "counterexample.json").read_text())
    ]
    cells = np.ones((len(boards), 65), dtype=np.int8)
    cells[:, 64] = 0
    for row, pos in zip(cells, boards, strict=True):
        for i, v in board(pos).items():
            row[i] = 2 + (v < 0)
    packed = []
    keys = []
    for k in range(3):
        idx, tests, w = parent(k, 8)
        data = []
        for chunk in np.array_split(cells, 32):
            data.append((codes[chunk[:, idx]] & tests).all(3) & (w != 0))
        packed.append(np.concatenate(data))
        keys.extend((k, i) for i in range(len(w)))
    act = np.concatenate(packed, axis=2)
    rows = []
    for name, x in [
        ("legal", act[:, 56:58]),
        ("global_count", act.sum(1)),
        ("all_origins", act),
    ]:
        groups = defaultdict(Counter)
        for row, y in zip(x, demand, strict=True):
            groups[row.tobytes()][int(y)] += 1
        errors = [min(c[-1], c[1]) for c in groups.values()]
        rows.append(
            [
                name,
                len(groups),
                sum(i > 0 for i in errors),
                sum(errors),
                int((x[a] != x[b]).sum()),
            ]
        )
    table(
        "access.csv",
        "readout signatures conflicts unavoidable_errors witness_differences",
        rows,
    )
    table(
        "probes.csv",
        "origin history base_index left right",
        [
            [
                chr(65 + p % 8) + str(p // 8 + 1),
                *keys[i],
                int(act[a, p, i]),
                int(act[b, p, i]),
            ]
            for p, i in zip(*np.nonzero(act[a] != act[b]), strict=True)
        ],
    )


if __name__ == "__main__":
    main()
