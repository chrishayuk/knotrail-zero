"""Reachable counterexamples. Change previous moves, never edit discs."""

from journal import save, use, binary, table
from inspect_pair import witness
from score import Batch, raw
from compare import flipped, options
from rounds import state
from games import replay
import json
import numpy as np


def variants(path, n):
    b, s = replay(8, [-1 if i == 64 else i for i in path[:-n]])
    frontier = {state(b, s): (b, path[:-n])}
    for t in range(n):
        nxt = {}
        for b, h in frontier.values():
            for a in sorted(set(path[-n:]) - set(h[-t:] if t else [])):
                if a == 64:
                    if options(b, s) or not options(b, -s):
                        continue
                    child = b
                else:
                    flips = flipped(b, s, a)
                    if not flips:
                        continue
                    child = b | dict.fromkeys([a, *flips], s)
                nxt.setdefault(state(child, -s), (child, h + bytes([a])))
        frontier = nxt
        s = -s
    return {pos: h for pos, (b, h) in frontier.items() if options(b, s) == [56, 57]}


def main():
    sample = json.loads((use / "results/swings.json").read_text())["better"]
    path = bytes.fromhex(sample["prefix"]) + bytes([48, 49])
    pos = state(witness()[1], 1)
    report = []
    for n in (4, 6, 8, 10, 12):
        panel = variants(path, n)
        assert pos in panel
        panel[pos] = path
        boards = [pos, *[key for key in panel if key != pos]]
        d = Batch(1, boards)
        assert (d.sizes == 2).all()
        lab = np.array(
            [
                list(map(int, row.split()))[1::2]
                for row in binary("inspect", 1, raw(boards)).splitlines()
            ]
        )
        assert tuple(lab[0]) == (-1, 1)

        def dist(x):
            return (x.reshape(len(boards), -1) != x[:2].reshape(1, -1)).sum(1)

        delta = dist(d.flags) + dist(d.z) + dist(d.context)
        rev = lab[:, 0] > lab[:, 1]
        report.append(
            [
                n,
                len(boards),
                int(rev.sum()),
                int((delta == 0).sum()),
                int((rev & (delta == 0)).sum()),
                int(delta[rev].min()) if rev.any() else "-",
            ]
        )
        print(report[-1], flush=True)
        if (rev & (delta == 0)).any():
            j = int(np.flatnonzero(rev & (delta == 0))[0])
            save(
                "twins.json",
                json.dumps(
                    [
                        dict(
                            path=panel[boards[i]].hex(),
                            mine=boards[i][0],
                            theirs=boards[i][1],
                            wdl=lab[i].tolist(),
                        )
                        for i in [0, j]
                    ],
                    indent=2,
                )
                + "\n",
            )
            break
    table(
        "twins.csv",
        "suffix variants opposite identical opposite_identical min_dist",
        report,
    )


if __name__ == "__main__":
    main()
