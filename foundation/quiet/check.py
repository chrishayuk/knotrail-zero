"""Independent universal check on column domains. No teacher or native player."""

from assess import *
from functools import lru_cache
from math import prod
import sys

sys.path.insert(0, str(home.parent / "disagree"))
from audit8 import legal, win, signature, board


def segments():
    for x in range(7):
        for y in range(6):
            for i, j in [(0, 1), (1, 0), (1, 1), (1, -1)]:
                pts = [(x + i * n, y + j * n) for n in range(4)]
                if all(0 <= u < 7 and 0 <= v < 6 for u, v in pts):
                    yield [
                        (u, sum(1 << v for a, v in pts if a == u))
                        for u in sorted({z[0] for z in pts})
                    ]


lines = list(segments())
assert len(lines) == 69


@lru_cache(65536)
def project(domain, suffix, attacker):
    must = 63
    may = 0
    vertical = False
    for val in domain:
        parts = [int(x) for x in bin(val)[2:]][1:] + list(suffix)
        assert len(parts) <= 6

        mask = sum(1 << j for j, z in enumerate(parts) if z == attacker)
        must &= mask
        opp = ((1 << len(parts)) - 1) ^ mask
        may |= opp
        vertical |= any((opp & (15 << j)) == (15 << j) for j in range(3))
    return must, may, vertical


def verify_rule(f, rule, source):
    tests, head, veto, quiet = rule
    domains = [tuple(n for l, r in runs for n in range(l, r + 1)) for runs in tests]
    p, a, n, k, code, _ = source
    assert quiet == bool(k) and veto == (a if n < 0 else -1)
    attack = int(veto < 0)
    ctx = [()] * 7
    c = Counter()

    def bits():
        return [project(d, b, attack) for d, b in zip(domains, ctx)]

    def push(i, role):
        ctx[i] += (role,)
        b = bits()
        if role != attack:
            # Never mix vertically stacked cells from different values of a single column.
            assert not b[i][2]
            assert not any(
                all(b[j][1] & v == v for j, v in line)
                for line in lines
                if len(line) > 1 and i in [j for j, v in line]
            )

    def walk(node, fuel):
        assert fuel > 0
        move, children = f[node]
        push(move, attack)
        b = bits()
        if not children:
            assert any(all(b[j][0] & v == v for j, v in line) for line in lines)
            c["leaves"] += 1
            word = str(move) + "!"
        else:
            assert len(children) == 7
            valid = [j for j, x in enumerate(children) if x != -1]
            assert valid
            c["reply_edges"] += len(valid)
            c["groups"] += len(set(children[j] for j in valid))
            word = str(move)
            for j, x in enumerate(children):
                if x == -1:
                    assert all(
                        v.bit_length() - 1 + len(ctx[j]) == 6 for v in domains[j]
                    )
                    word += "-"
                else:
                    assert 0 <= x < node
                    push(j, 1 - attack)
                    word += walk(x, fuel - 1)
                    ctx[j] = ctx[j][:-1]
        ctx[move] = ctx[move][:-1]
        return word

    if veto >= 0:
        push(veto, 1)
    assert walk(head, abs(n)) == code
    return c


def view(p):
    colour = "XO"[len(p) % 2]
    return [
        int("1" + "".join("1" if x == colour else "0" for x in stack), 2)
        for stack in board(p)
    ]


def replay(prog, i, rev, p, forced=None):
    _, node, d, _ = prog["rules"][i]
    mirror = lambda x: 6 - x if rev else x
    q = p + (str(mirror(d)) if d >= 0 else "")
    assert not win(q)
    leaves = Counter()
    plays = {}

    def go(line, id, root):
        m, children = prog["strategy"][id]
        m = mirror(m)
        if root and forced != None:
            m = forced
        assert str(m) in legal(line)
        plays[line] = m
        s = line + str(m)
        if win(s):
            leaves[len(s) - len(q)] += 1
            return
        assert legal(s) and len(children) == 7
        for reply in legal(s):
            assert not win(s + reply)
            t = children[mirror(int(reply))]
            assert t >= 0
            go(s + reply, t, False)

    go(q, node, True)
    return plays, leaves


def audit():
    c = Counter()
    for h in range(6):
        g = load(f"compiled{h}")
        proofs = load(f"proof{h}")
        for i, (rule, proof) in enumerate(zip(g["rules"], proofs, strict=True)):
            c.update(verify_rule(g["strategy"], rule, proof))
            c["proofs"] += 1
            c["quiet"] += rule[3]
            assert all(
                any(l <= x <= r for l, r in ranges)
                for x, ranges in zip(view(proof[0]), rule[0])
            )
        print(h, c, flush=True)
    return c


if __name__ == "__main__":
    d = audit()
    if "--record" in sys.argv:
        save("universal", dict(d))
    else:
        assert load("universal") == d
