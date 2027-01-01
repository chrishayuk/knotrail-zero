"""Independent replay of the conclusions the recorded exhibits let visitors test."""

from cases import load, address, lines
from panel import apply, options, start
from score import replay, move
from parity import flips


def sq(m):
    return "pass" if m == 64 else "ABCDEFGH"[m % 8] + str(1 + m // 8)


def other(c):
    return "BW"[c == "B"]


def read(b):
    return "".join(b).replace("B", "x").replace("W", "o")


def result(b, c):
    t = b.count(c) - b.count(other(c))
    return (t > 0) - (t < 0)


def edge(b, c, label):
    m = next(i for i in range(65) if sq(i) == label)
    alt = list(b)
    apply(alt, c, m)
    return alt, other(c)


def claims():
    d = load("node305")
    assert d["pins"] == load("edit")
    assert len(d["rows"]) == 16 and sum(r["good"] for r in d["rows"]) == 6
    for r in d["rows"]:
        b, c = start(), "B"
        for label in r["opening"]:
            b, c = edge(b, c, label)
        changed = set()

        def every(b, c):
            ms = options(b, c)
            if not ms:
                c = other(c)
                ms = options(b, c)
            for m in ms:
                changed.update(flips(b, c, m))
                every(*edge(b, c, sq(m)))

        every(b, c)
        safe = [m for m, v in enumerate(b) if v != "." and m not in changed]
        i = r["cell"]
        assert safe == r["truth"] and (i in safe) == r["good"]
        assert i in r["left"][-1] and i not in r["right"][-1]
        for j, (board, turn) in enumerate(r["states"]):
            assert read(b) == board and (1 if c == "B" else -1) == turn
            if j < len(r["line"]):
                b, c = edge(b, c, r["line"][j])
        assert (read(b)[i] == r["states"][0][0][i]) == r["good"]
    print("Node 305 verified all 16 changed claims")


def strategies():
    for d in load("decision"):
        b, side = replay(d["path"])
        assert options(b, side) == d["legal"]
        assert {str(k): move(b, side, k) for k in d["legal"]} == d["values"]

        def check(b, c, t):
            assert read(b) == t["board"] and t["side"] == (1 if c == "B" else -1)
            allowed = {sq(i) for i in options(b, c)}
            if not allowed and options(b, other(c)):
                allowed.add("pass")
            children = t["children"]
            if allowed and c == side:
                assert len(children) == 1 and set(children) <= allowed
            else:
                assert set(children) == allowed
            score = min(
                (check(*edge(b, c, k), sub) for k, sub in children.items()),
                default=result(b, side),
            )
            assert t["result"] == score
            return score

        for t, scores, k in zip(
            d["roots"], [d["scores"], d["off"]], ["full", "intervention"], strict=True
        ):
            assert sq(d["legal"][scores.index(max(scores))]) == next(
                iter(t["children"])
            )
            assert check(b, side, t) == d[k][1]
    print("Node 1044 verified all legal defences on both recorded trees per board")


if __name__ == "__main__":
    claims()
    strategies()
    for collection in address().values():
        for r in collection.values():
            b, c = replay(r["path"])
            assert {sq(i): move(b, c, i) for i in options(b, c)} == r["wdl"]
    lines()
    print("Verified address outcomes and game 6077")
