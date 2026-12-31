from bindings import incidence
from itertools import permutations
import ctypes as ct


def assignments(g):
    for i, (neg, pat, obs, use, rnd) in enumerate(g["rules"]):
        if not g["edges"][i]:
            continue
        seen = {tuple(x) for _, _, x in obs}
        seen.update([tuple(6 - j for j in x) for x in seen])
        for vals in permutations(range(7), len(set(pat))):
            v = tuple(vals[sorted(set(pat)).index(j)] for j in pat)
            a, b, *tail = v[neg:]
            t, c = tail or [-1, -1]
            flags = use + 2 * (v in seen) + 4 * rnd + 8 * (use and t < 0) + 16
            yield (v[0] if neg else -1, a, b, i, t, c, flags)


class Join:
    def __init__(self, g):
        text = (
            " ".join(map(str, incidence(g["clauses"])))
            + "\n"
            + "\n".join(" ".join(map(str, r)) for r in assignments(g))
        )
        l = self.lib = ct.CDLL("work/relations/join.lib")
        l.setup.argtypes = [ct.c_char_p]
        l.setup.restype = ct.c_void_p
        l.bind_actions.argtypes = [
            ct.c_void_p,
            ct.c_uint64,
            ct.c_uint64,
            ct.c_int,
            ct.POINTER(ct.c_int),
        ]
        l.drop.argtypes = [ct.c_void_p]
        l.drop.restype = None
        self.ptr = l.setup(text.encode())
        self.buf = (ct.c_int * (2 * 7 * 7 * 50 * 10))()

    def __del__(self):
        self.lib.drop(self.ptr)

    def __call__(self, p, a):
        if len(p) > 34:
            return []
        h = [0] * 7
        u = v = 0
        for j in map(int, p):
            u, v = v, u | (1 << (7 * j + h[j]))
            h[j] += 1
        n = self.lib.bind_actions(self.ptr, u, v, a, self.buf)
        return [self.buf[i : i + 10] for i in range(0, n, 10) if self.buf[i + 7]]


def decide(rows, k, a, z, flags):
    ban = False
    for d, x, *_, f, easy, need in rows:
        if not (f >> k) & 1:
            continue
        if d < 0:
            return x, [r for r in rows if r[:2] == [d, x] and r[7] >> k & 1]
        ban = True
    if ban:
        opts = [j for j in [3, 2, 4, 1, 5, 0, 6] if j != a and flags >> j & 1]
        if opts:
            return max(opts, key=z.__getitem__), None
    return a, None


def dispatch(t, r, flags):
    if t == "finish":
        assert flags & 128
        return next(j for j in range(7) if flags >> j & 1), None
    if isinstance(t, tuple):
        block, c = t
        return (block, None) if r != block else (c, "finish")
    if t[0][8] >> r & 1:
        return r, None
    _, _, b, block, c, *_ = next(v for v in t if v[6] >> r & 1)
    return b, ("finish" if block < 0 else (block, c))
