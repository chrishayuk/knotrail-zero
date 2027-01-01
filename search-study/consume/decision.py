"""Extract two opposite consequences with the same learned path, after qualification."""

from shared_v import res, study, store
from matches import check, replay, state, options, apply
from validate_node import setup
from fast import call
from node305 import coords
import json


def board(b):
    return "".join({1: "x", -1: "o", 0: "."}[b.get(i, 0)] for i in range(64))


def expand(b, side, own, k, seq):
    node = {"board": board(b), "side": side, "children": {}}
    legal = options(b, side)
    if not legal:
        if not options(b, -side):
            node["result"] = check(seq.hex(), 0 if own == 1 else 1, None) - 1
            return node
        legal = [64]
    elif side == own:
        chosen = int(call(1, "pick", [state(b, side)], "single")[0].split()[k])
        assert chosen in legal
        legal = [chosen]
    for move in legal:
        c = b.copy()
        if move != 64:
            apply(c, side, move)
        key = coords(move) if move != 64 else "pass"
        node["children"][key] = expand(c, -side, own, k, seq + bytes([move]))
    node["result"] = min(x["result"] for x in node["children"].values())
    return node


def run():
    setup()
    cases = json.loads((res / "examples.json").read_text())
    chosen = []
    for root in [263, 397]:
        row = next(
            r
            for r in cases
            if r["k"] == 1
            and r["node"] == 1044
            and r["root"] == root
            and r["family"] == "random"
        )
        path = bytes.fromhex(row["path"])
        b, s = replay(8, [i if i < 64 else -1 for i in path])
        branches = [expand(b, s, s, k, path) for k in range(2)]
        for k, name in enumerate(["full", "intervention"]):
            assert list(branches[k]["children"]) == [coords(row[name][0])]
            assert branches[k]["result"] == row[name][2]
        data = list(map(int, call(1, "details", [state(b, s)], "single")[0].split()))
        mask = data[0]
        assert data[1 : 1 + len(row["legal"])] == row["scores"]
        row["marked"] = [j for j in range(64) if mask >> j & 1]
        row["roots"] = branches
        chosen.append(row)
    data = json.dumps(chosen, sort_keys=True, separators=(",", ":"))
    store("decision.json", data + "\n")
    (study / "decision.html").write_text(
        (study / "decision.in").read_text().replace("__CASES__", data)
    )
    print("checked full trees", len(data))


if __name__ == "__main__":
    run()
