"""Direct lab. No solver, model of the opponent or neural dependency."""

import sys

sys.path.insert(0, "foundation/rc2")
from common import *

assert g == "c"
U = Path("work/direct")
B = Path("foundation/direct")
R = B / "results"
p4 = ct.CDLL(str(U / "player.lib"))
p4.group_key.argtypes = [ct.c_char_p]
p4.group_key.restype = ct.c_uint64
p4.load_policy.argtypes = [ct.c_char_p]
p4.load_policy.restype = ct.c_void_p
p4.score_actions.argtypes = [ct.c_void_p, ct.c_char_p, ct.POINTER(ct.c_int)]
p4.release_policy.argtypes = [ct.c_void_p]
p4.release_policy.restype = p4.score_actions.restype = None


def unpack(p):
    return "".join(map(str, bytes.fromhex(p)))


def pack(line):
    return bytes(map(int, line)).hex()


def group(p):
    return p4.group_key(p.encode())


def starts(n, seed, extra=()):
    from gzip import open as gz

    prior = set()
    prior.update(
        "".join(str(int(c) - 1) for c in s)
        for s in Path("results/championship/openings.txt").read_text().splitlines()[1:]
    )
    for tag in ["championship2", "clock-cup"]:
        prior.update((Path("results") / tag / "openings.txt").read_text().splitlines())
    with gz("foundation/native-clock/records.gz") as f:
        prior.update(json.loads(next(f))["roots"].splitlines())
    for h in range(6):
        prior.update(map(unpack, read(Z / f"c-train{h}.gz")["private"]))
    for h in range(2):
        prior.update(map(unpack, read(Z / f"c-test{h}.gz")))
    prior.update(extra)
    seen = {group(p) for p in prior if len(p) == 6}
    r = Random(seed)
    out = []
    for _ in range(200000):
        s = "".join(str(r.randrange(7)) for k in range(6))
        q = group(s)
        if q % 2 and q not in seen:
            out.append(s)
            seen.add(q)
            if len(out) == n:
                return out
    raise ValueError(len(out))


class Model:
    def __init__(self, spec):
        self.p = p4.load_policy(spec.encode())

    def __del__(self):
        p4.release_policy(self.p)

    def score(self, line):
        a = (ct.c_int * 7)()
        p4.score_actions(self.p, line.encode(), a)
        return tuple(a)

    def __call__(self, line, s):
        z = self.score(line)
        return max([3, 2, 4, 1, 5, 0, 6], key=z.__getitem__)


def games(roots, player, rival=lambda line, s: base(s)):
    pairs = []
    for root in roots:
        row = []
        for seat in range(2):
            line = root
            s = replay(pack(root))
            while ms := moves(s):
                m = (player if len(line) % 2 == seat else rival)(line, s)
                assert m in ms
                s = play(s, m)
                line += str(m)
            row.append([line[6:], margin(s) * (-1) ** (len(line) + seat)])
        pairs.append(row)
    return pairs


def points(data):
    return [50 + 25 * (x[1] + y[1]) for x, y in data]


if __name__ == "__main__":
    dev = starts(256, 981110)
    save(R / "dev.gz", dev)
    for name in sys.argv[2:]:
        m = Model((U / name).read_text())
        data = games(dev, m)
        save(R / f"{name}.gz", data)
        print(name, mean(points(data)), flush=True)

p4.guarded.argtypes = p4.score_actions.argtypes
p4.guarded.restype = None


class Guarded(Model):
    def score(self, line):
        a = (ct.c_int * 7)()
        p4.guarded(self.p, line.encode(), a)
        return tuple(a)
