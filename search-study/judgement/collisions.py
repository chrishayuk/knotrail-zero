"""Find legal pairs sharing all observable inputs but requiring different moves."""

from journal import binary, save, use, table
from score import raw, Batch
from twins import variants
from inspect_pair import pair
from rounds import state
from games import replay
from convert import apply, choices
from collections import defaultdict
import json
import numpy as np


def margin(b, s):
    ops = choices(b, s)
    if not ops:
        if not choices(b, -s):
            return sum(b.values())
        return margin(b, -s)
    return (min if s < 0 else max)(margin(apply(b, s, m), -s) for m in ops)


def example(pos, path):
    b, s = replay(8, [-1 if m == 64 else m for m in path])
    assert state(b, s) == pos
    b = {i: v * s for i, v in b.items()}
    return dict(
        path=path.hex(),
        board=[
            "".join({1: "X", -1: "O", 0: "."}[b.get(i, 0)] for i in range(j, j + 8))
            for j in range(0, 64, 8)
        ],
        margins=[margin(apply(b, 1, m), -1) for m in (56, 57)],
    )


def main():
    sample = json.loads((use / "results/swings.json").read_text())["better"]
    path = bytes.fromhex(sample["prefix"]) + bytes([48, 49])
    panel = variants(path, 10)
    boards = list(panel)
    lab = np.array(
        [
            list(map(int, row.split()))[1::2]
            for row in binary("inspect", 1, raw(boards)).splitlines()
        ]
    )
    assert len(boards) == len(lab)
    ds = [Batch(k, boards) for k in range(3)]
    flags = ds[1].flags
    mask = flags[::2, pair].all(1) & ~flags[1::2, pair].any(1)
    outputs = []
    candidates = []
    for name, features in [
        ("pair", []),
        ("contexts", [d.context for d in ds]),
        ("all", [flags, *[d.z for d in ds], *[d.context for d in ds]]),
    ]:
        groups = defaultdict(list)
        for i in np.flatnonzero(mask):
            groups[tuple(x[2 * i : 2 * i + 2].tobytes() for x in features)].append(
                int(i)
            )
        conflicts = errors = 0
        for members in groups.values():
            left = [i for i in members if lab[i, 0] > lab[i, 1]]
            right = [i for i in members if lab[i, 0] < lab[i, 1]]
            if left and right:
                conflicts += 1
                errors += min(len(left), len(right))
                for i in left:
                    for j in right:
                        if name != "all":
                            break
                        distance = (boards[i][0] ^ boards[j][0]).bit_count()
                        candidates.append(
                            (
                                distance,
                                int(lab[j, 0] - lab[j, 1] - lab[i, 0] + lab[i, 1]),
                                i,
                                j,
                            )
                        )
        outputs.append([name, int(mask.sum()), len(groups), conflicts, errors])
    table(
        "collisions.csv",
        "inputs matching_boards signatures conflicts unavoidable_errors",
        outputs,
    )
    if candidates:
        _, _, i, j = min(candidates)
        cases = [example(boards[t], panel[boards[t]]) for t in [i, j]]
        assert np.array_equal(np.sign([c["margins"] for c in cases]), lab[[i, j]])
        for d in ds:
            v = d.predictions(ds.index(d))
            assert np.array_equal(v[:, 2 * i : 2 * i + 2], v[:, 2 * j : 2 * j + 2])
        save("counterexample.json", json.dumps(cases, indent=2) + "\n")
    print(outputs)


if __name__ == "__main__":
    main()
