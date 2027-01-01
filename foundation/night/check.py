"""Small pre-flight checks using historical inputs only."""

import json
from pathlib import Path
from priorities import nominate, trial
from qualification import trajectory, proof, match, earlier_othello
from evidence import load, foundation
from learners import cycle


def check():
    assert len({r["root"] for r in earlier_othello()}) == 5 * 2048
    ns = {}
    for cell in json.loads(Path("foundation/night/Refutation.ipynb").read_text())[
        "cells"
    ]:
        if cell["cell_type"] == "code":
            exec("".join(cell["source"]), ns)
    assert trajectory({1}, [{2}, {1, 2}])[1]["recovered"] == [1]
    for g in "co":
        panel = load(foundation / f"{g}0.gz")["discovery"]["rows"]
        assert nominate([(1, 1, True)], panel)["examined"] == 1
        p = tuple(load(foundation / f"{g}-boards.json")["ends"][0])
        model = load(foundation / f"{g}0-net.json")["models"][-1]
        win, _ = proof(g, p, model)
        print(g, "original sample win", win)
    assert callable(trial) and callable(match) and cycle.exe.is_file()
    print("Notebook and both native inference adapters OK")


if __name__ == "__main__":
    check()
