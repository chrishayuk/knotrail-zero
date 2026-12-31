"""Graph-only controller. Feed-forward predicates over the present landing map."""

from taclib import *
import functools

lib = ct.CDLL(str(W / "static.lib"))
ptr, num = ct.c_void_p, ct.c_int
lib.compile_bank.argtypes = [num, ct.POINTER(num)]
lib.compile_bank.restype = ptr
lib.dispose.argtypes = [ptr]
lib.dispose.restype = None
lib.invoke_bank.argtypes = [ptr, ct.c_char_p, ct.POINTER(num)]
lib.invoke_bank.restype = num
modes = [
    "priority",
    "fresh",
    "positive",
    "negative",
    "frequency",
    "random",
    "short",
    "compose",
]
order = (3, 2, 4, 1, 5, 0, 6)


class Policy:
    def __init__(self, e, base):
        self.rules = e["tactical"]
        table = []
        for word, flag, edge, ids in self.rules:
            assert 1 <= len(word) <= 10 and not word[0] and max(word) - min(word) <= 6
            table.extend([len(word)] + word + [0] * (10 - len(word)))
        self.code = lib.compile_bank(len(self.rules), (num * len(table))(*table))
        self.buf = (num * (len(self.rules) * 14))()
        self.f = Forest(e["models"]["old"])
        self.cut = e["plan"]["fallback"]
        self.base = base

    def close(self):
        lib.dispose(self.code)
        self.lookup.cache_clear()

    def hits(self, p):
        n = lib.invoke_bank(self.code, p.encode(), self.buf)
        entries = []
        for j in self.buf[:n]:
            i, t = divmod(j, 14)
            w, fl, *_ = self.rules[i]
            entries.append(
                (i, fl, "".join(str(t % 7 + x * (1 if t < 7 else -1)) for x in w))
            )
        return entries

    @functools.lru_cache(64000)
    def lookup(self, p):
        z = self.f.scores(p)
        a = choose(z, int(self.base(p)[0]), self.cut)
        f = mask(p.encode())
        assert f >= 0 and (f >> a) & 1, (p, f, a)
        return a, z, f, [] if f & 128 else self.hits(p)

    def decide(self, p, k, plan=""):
        a, z, f, hits = self.lookup(p)
        if f & 128 or k == "original":
            return a, ""
        if plan:
            assert f >> int(plan[0]) & 1
            return int(plan[0]), plan[1:]
        bit = {"frequency": 2, "random": 4, "compose": 9}.get(k, 1)
        yes = {}
        no = set()
        for i, fl, s in hits:
            if not fl & bit or (k == "short" and len(s) > 4):
                continue
            m = int(s[0])
            if len(s) % 2:
                yes.setdefault(m, s[1:])
            else:
                no.add(m)
        assert not yes.keys() & no
        if k != "negative" and yes:
            m = (
                a
                if a in yes
                else max((j for j in order if j in yes), key=z.__getitem__)
            )
            return m, "" if k == "fresh" else yes[m]
        if k != "positive" and a in no:
            valid = [j for j in order if f >> j & 1 and j not in no]
            if valid:
                return max(valid, key=z.__getitem__), ""
        return a, ""


from contextlib import contextmanager


@contextmanager
def loadgraph(h):
    db, pin, e = graph(h)
    with pipe([binary, "base", db, pin]) as prior:
        pol = Policy(e, prior)
        try:
            yield pol
        finally:
            pol.close()
