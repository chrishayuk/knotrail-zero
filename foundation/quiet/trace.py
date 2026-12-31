"""Diagnostic comparison of acquired grants, the older grammar and complete legal strategies."""

from further import *
from play import follow
from audit8 import get


def compare():
    before = set()
    after = set()
    proofs = prior("oraclefresh")
    for i, (ys, (a, *_), words, b) in enumerate(
        zip(load("baseline"), prior("fresh0"), proofs, load("bounds"), strict=True)
    ):
        top = max(v for v in ys if v is not None)
        if ys[a] == top:
            continue
        if any(
            (len(w) % 2 and ys[a] != 1) or (not len(w) % 2 and int(w[0]) == a)
            for w in words
        ):
            before.add(i)
        if (b[-2] >= 0 and ys[a] != 1) or b[-1] >= 0:
            after.add(i)
    print(len(before), len(after), len(before & after))
    return [len(before), len(after), len(before & after)]


def evaluate():
    # Run the actual direct dispatch over every legal reply to each quiet first move.
    # This explicitly invokes the attack in a negative proof for audit only.
    c = Counter()
    for x in load("response"):
        g = load(f'compiled{x["h"]}')
        p = x["p"]
        _, node, d, _ = g["rules"][x["k"]]
        plays, leaves = replay(g, x["k"], x["mirror"], p)

        def test(q, token):
            m = plays[q]
            s = q + str(m)
            if win(s):
                return 1
            count = 0
            for b in legal(s):
                a, next_token = follow(g, token, int(b))
                assert plays[s + b] == a
                c["dispatches"] += 1
                count += test(s + b, next_token)
            return count

        c["arguments"] += 1
        n = test(x["q"][:-1], (node, x["mirror"]))
        assert n == sum(leaves.values())
        c["complete"] += n
    y = dict(zip(path(), load("pathgrades"), strict=True))
    for r in load("interventions"):
        h = r["h"]
        k = r["k"]
        assert load(f"graph{h}")["edges"][k] == r["edge"]
        a, b, z = r["moves"]
        assert a == z != b
        if r["i"] == 19071:
            p = "5564011321315213"
            turns = r["check"]["played"]
            assert turns[p] == 2 and y[p][2] == 1 and y[p][3] == -1
            assert turns[p + "23"] == 3 and y[p + "23"][3] == -1 and y[p + "23"][5] == 1
    return c


if __name__ == "__main__":
    report = [compare(), evaluate()]
    print(report)
    save("trace", report)
