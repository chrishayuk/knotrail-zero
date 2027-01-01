from parity import flips


def options(b, turn):
    return [j for j in range(64) if flips(b, turn, j)]


def apply(b, turn, m):
    if m == 64:
        assert not options(b, turn) and options(b, "W" if turn == "B" else "B")
        return
    captures = flips(b, turn, m)
    assert captures, m
    for a in [m] + captures:
        b[a] = turn


def start():
    return list("." * 27 + "WB......BW" + "." * 27)
