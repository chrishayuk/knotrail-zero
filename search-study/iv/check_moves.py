"""Reconstruct a sample of the deployed Rust decisions in Python."""

import gzip
import csv
from chain import programs
from challenge import possible, at
from compare import folder, options, flipped, table
from verify import policy, score


def mask(b, p, arm):
    if arm == 0:
        return set()
    if arm == 1:
        return set(range(64))
    seen = set(p["base"])
    for step in range([0, 0, 0, 1, 2, 64, 2][arm]):
        added = set()
        for rule in p["first" if step == 0 else "second"]:
            for a, s in possible(rule, seen):
                if a in b and all(b.get(other) == b[a] for other in s):
                    added.add(a)
        if added <= seen:
            break
        seen.update(added)
    return seen


def run():
    ledger = []
    for k, p in enumerate(programs):
        model = policy(folder / str(671104 + k) / "4-1.policy")
        w = [
            list(map(float, row.split()[3:]))
            for row in (folder / f"channels/{k}.weights").read_text().splitlines()
        ]
        for tag in ["", "repeat-"]:
            totals = [0] * (6 + bool(tag))
            with gzip.open(folder / f"channels/{tag}{k}.gz", "rt") as f:
                for key, arm, side, _, path in csv.reader(f):
                    if int(key) % 1000 >= 4:
                        continue
                    b = {28: 1, 35: 1, 27: -1, 36: -1}
                    arm = int(arm)
                    for t, a in enumerate(bytes.fromhex(path)):
                        if a != 64:
                            if t >= 16 and t % 2 == int(side):
                                gate = mask(b, p, arm)

                                def calc(move):
                                    v = score(model, b, move)
                                    for j in range(9):
                                        q = at(move, j // 3 - 1, j % 3 - 1)
                                        if q in gate:
                                            v += w[min(5, arm)][
                                                3 * j + {0: 0, 1: 1, -1: 2}[b.get(q, 0)]
                                            ]
                                    return v

                                assert calc(a) == max(map(calc, options(b, 1)))
                                totals[arm] += 1
                            captured = flipped(b, 1, a)
                            assert captured
                            b.update(dict.fromkeys([a, *captured], 1))
                        b = {a: -c for a, c in b.items()}
            assert min(totals) > 0
            ledger.extend([[k, tag or "initial", i, n] for i, n in enumerate(totals)])
    table("channels/replay.csv", "model sample arm decisions", ledger)
    print("independently reconstructed", sum(row[-1] for row in ledger))


if __name__ == "__main__":
    run()
