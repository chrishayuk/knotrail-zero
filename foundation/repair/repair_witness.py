"""Explore switch authority with terminal witnesses, separated from learned routing."""

from common import out, here, load, write, digest
from repair_exam import observe
from evidence import pair, Random
from world import advance, moves, outcome
from qualification import root_board
import subprocess


def panel(j):
    data = load(out / f"panel{j}.gz")
    records = []
    for idx, (root, s) in enumerate(zip(data["paths"], data["signals"], strict=True)):
        p = tuple(root)
        b = root_board("o", p)
        tapes = {"": s["y"]}

        def trial(mode):
            seq = []
            events = []

            def visit(board, t, side, policy):
                legal = moves("o", board)
                if not legal:
                    return outcome("o", board) == side
                if side < 0:
                    return all(
                        visit(advance("o", board, a), t + (a,), 1, policy)
                        for a in legal
                    )
                offers, x = observe(board, t)
                if x is not None and (mode != "hold" or t == p):
                    suffix = bytes(t[len(p) :]).hex()
                    if suffix not in tapes:
                        tapes[suffix] = pair(
                            "o",
                            board,
                            t,
                            Random(int(digest(["repair/witness", t]), 16)),
                        )
                    old = policy
                    default = 0 if mode == "reset" else policy
                    y = tapes[suffix]
                    switch = any(
                        y[k + default] <= 0 and y[k + 1 - default] == 1
                        for k in range(0, 12, 2)
                    )
                    policy = 1 - default if switch else default
                    events.append((suffix, old, policy))
                a = offers[policy]
                seq.append(a)
                return visit(advance("o", board, a), t + (a,), -1, policy)

            win = visit(b, p, 1, 0)
            return [int(win), bytes(seq).hex(), events]

        trials = {mode: trial(mode) for mode in ("hold", "reset", "retain")}
        records.append(dict(tapes=tapes, trials=trials))
    a, b = [set(data["models"][k]["wins"]) for k in ("A", "B")]
    sets = {}
    for mode in ("hold", "reset", "retain"):
        streams = [r["trials"][mode] for r in records]
        q = "".join(
            bytes(root).hex() + " " + seq[1] + "\n"
            for root, seq in zip(data["paths"], streams, strict=True)
        )
        flags = list(
            map(
                int,
                subprocess.check_output(
                    ["work/f2/verify-o"], input=q, text=True
                ).split(),
            )
        )
        assert flags == [r[0] for r in streams]
        wins = sets[mode] = {i for i, v in enumerate(flags) if v}
        assert a <= wins
        print(
            j,
            mode,
            len(wins),
            "gain",
            len(wins - a),
            "novel",
            len(wins - (a | b)),
            "lost from hold",
            len(sets["hold"] - wins),
        )
    assert sets["hold"] <= sets["retain"]
    write(here / f"witness{j}.gz", records)


if __name__ == "__main__":
    for j in range(2):
        panel(j)
