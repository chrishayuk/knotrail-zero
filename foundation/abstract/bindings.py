"""Direct execution from a graph export. Contains no search or outcome reader."""

from itertools import permutations
import ctypes as ct
from pathlib import Path


def rows(program, cut=-1):
    for i, (deny, kind, pat, fixed, parents, child) in enumerate(program["patterns"]):
        if i == cut or cut >= 0 and child == cut:
            continue
        if "edges" in program and (
            not program["edges"][i] or child >= 0 and not program["edges"][child]
        ):
            continue
        if child >= 0:
            assert child < i
            _, kind, last, *_ = program["patterns"][child]
            assert last == [pat[-3:].index(x) for x in pat[-3:]]
        assert (pat[-2] == pat[-1]) == (kind != 0)
        orig = set(map(tuple, fixed))
        orig.update(tuple(6 - j for j in v) for v in fixed)
        for vals in permutations(range(7), len(set(pat))):
            t = tuple(vals[sorted(set(pat)).index(j)] for j in pat)
            head = t[deny:]
            a = head[0]
            b, c = head[1:3] if len(head) == 5 else (-1, -1)
            yield (
                i,
                kind,
                t[0] if deny else -1,
                a,
                b,
                c,
                *t[-2:],
                int(t in orig) if fixed else -1,
            )


def incidence(terms):
    masks = set()
    for _, clause in terms:
        for x in range(7):
            for y in range(6):
                points = [(x, y)] + [(x + dx, y + dy) for dx, dy, _ in clause]
                if all(0 <= i < 7 and 0 <= j < 6 for i, j in points):
                    masks.add(sum(1 << (7 * i + j) for i, j in points))
    assert len(masks) == 69
    return sorted(masks)


class Matcher:
    def __init__(self, g, cut=-1, lib="work/abstract/roles.lib"):
        self.rows = list(rows(g, cut))
        mats = incidence(g["clauses"])
        text = (
            " ".join(map(str, [len(mats), *mats]))
            + "\n"
            + "\n".join(" ".join(map(str, r)) for r in self.rows)
        )
        self.lib = l = ct.CDLL(str(lib))
        l.compile_roles.argtypes = [ct.c_char_p]
        l.compile_roles.restype = ct.c_void_p
        l.free_roles.argtypes = [ct.c_void_p]
        l.free_roles.restype = None
        l.recognise_roles.argtypes = [
            ct.c_void_p,
            ct.c_uint64,
            ct.c_uint64,
            ct.POINTER(ct.c_int),
        ]
        l.recognise_roles.restype = None
        self.pointer = l.compile_roles(text.encode())

    def __del__(self):
        if hasattr(self, "pointer"):
            self.lib.free_roles(self.pointer)

    def __call__(self, p):
        heights = [0] * 7
        a = b = 0
        for x in map(int, p):
            a, b = b, a | (1 << (x * 7 + heights[x]))
            heights[x] += 1
        out = (ct.c_int * 70)()
        self.lib.recognise_roles(self.pointer, a, b, out)
        return [
            [self.rows[out[j]] for j in range(i, i + 14) if out[j] >= 0]
            for i in range(0, 70, 14)
        ]


def decide(hits, a, z, flags):
    if flags & 128:
        return a, None
    for row in hits:
        if row[2] < 0:
            return row[3], row
    veto = {r[2] for r in hits}
    if a in veto:
        opts = [j for j in (3, 2, 4, 1, 5, 0, 6) if (flags >> j) & 1 and j not in veto]
        if opts:
            return max(opts, key=z.__getitem__), None
    return a, None


def continue_plan(row, reply):
    i, t, d, a, b, c, x, y, se = row
    if b >= 0:
        if reply != b:
            return b, None
        return c, (i, t, d, c, -1, -1, x, y, se)
    if t == 2 and reply != x:
        return x, (i, 1, d, x, -1, -1, x, x, se)
    return y if reply == x else x, None
