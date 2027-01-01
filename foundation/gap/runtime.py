"""Standalone consumer. Needs only the pinned Core database and two generic binaries."""

from pathlib import Path
import ctypes as ct, json, subprocess, sys
from statistics import mean
from contextlib import contextmanager

BIN = Path("target/release/zero-gap")
E = Path("foundation/gap")
V = Path("work/gap")
Z2 = E / "results"
engine = ct.CDLL(str(V / "policy.lib"))
ptr = ct.c_void_p
char = ct.c_char_p
num = ct.c_int
for fn, types, result in [
    (engine.load_policy, [char], ptr),
    (engine.release_policy, [ptr], None),
    (engine.guarded, [ptr, char, ct.POINTER(num)], None),
    (engine.gap, [ptr, char, num, num, num], num),
    (engine.obs, [char, num, num, ct.POINTER(ct.c_ubyte)], num),
]:
    fn.argtypes = types
    fn.restype = result


class Forest:
    def __init__(self, text):
        self.p = engine.load_policy(text.encode())

    def __del__(self):
        engine.release_policy(self.p)

    def scores(self, line):
        z = (num * 7)()
        engine.guarded(self.p, line.encode(), z)
        return tuple(z)

    def delta(self, line, x, y, lead):
        return engine.gap(self.p, line.encode(), x, y, lead)


def textof(path, n):
    lines = path.read_text().splitlines()[: n + 1]
    assert len(lines) == n + 1
    return "\n".join(lines) + "\n"


def best(z):
    return sorted((3, 2, 4, 1, 5, 0, 6), key=z.__getitem__, reverse=True)[:2]


def choose(z, inc, cut):
    x, y = best(z)
    return inc if z[x] - z[inc] <= cut else x


def mix(xs):
    return [sum(v) // len(xs) for v in zip(*xs)]


def decide(models, plan, line, inc):
    old = models["old"].scores(line)
    if len(line) < plan["from"] or len(line) > plan["to"] or not plan["members"]:
        return choose(old, inc, plan["fallback"])
    rows = [models[k].scores(line) for k in plan["members"]]
    z = mix(rows + [old] * plan["blend"])
    x, y = best(z)
    if plan["pairs"] and z[x] - z[y] < 800000:
        d = mean(models[k].delta(line, x, y, z[x] - z[y]) for k in plan["pairs"])
        if d > plan["switch"]:
            return y
    return choose(z, inc, plan["fallback"])


def route(models, plan, original):
    return lambda line, s: decide(models, plan, line, original(line, s))


def call(op, path, pin, inputs=None):
    return json.loads(
        subprocess.check_output(
            [BIN, op, path, pin], input=json.dumps(inputs), text=True
        )
    )


@contextmanager
def player(path, pin):
    # No loader for the historical model files in this process.
    compiled = call("export", path, pin)
    bank = {k: Forest(v) for k, v in compiled["models"].items()}
    p = subprocess.Popen(
        [BIN, "base", path, pin],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )

    def original(line, s):
        print(line, file=p.stdin, flush=True)
        return int(p.stdout.readline())

    try:
        yield route(bank, compiled["plan"], original), original, compiled
    finally:
        p.stdin.close()
        assert p.wait() == 0


if __name__ == "__main__":
    with player(sys.argv[1], sys.argv[2]) as (f, _, _):
        for line in sys.stdin:
            print(f(line.strip(), None), flush=True)
