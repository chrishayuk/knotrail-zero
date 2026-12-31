"""Only this module produces new legal games. Never pass outcomes to prediction."""

import sys
import hashlib
from pathlib import Path

sys.path.insert(0, "foundation/control")
import teach
from teach import g
from paired import exe, pin

sys.path.insert(0, "foundation/ancestry")
lab = Path("work/ancestry")
out = Path("foundation/ancestry/results")
depths = (1, 2, 4, 8)
arms = ("reused", "direct", "ancestral", "cross", "prospective")


def provision():
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == pin
    seen = g.prepare()
    for group in g.load(g.out / "new-lessons.gz").values():
        for r in group:
            g.mark(seen, bytes.fromhex(r["id"]), True)
    for name in ["seed7", "seed8", "feedback9", "feedback10"]:
        for r, _ in g.load(g.out / f"{name}.gz"):
            g.mark(seen, bytes.fromhex(r), True)
    for f in ("starts", "extra", "native-starts"):
        for starts in g.load(teach.out / (f + ".json")):
            for s in starts:
                g.mark(seen, bytes.fromhex(s), True)
    g.write(lab / "excluded.gz", sorted(seen))
    entries = teach.programs()
    prior = g.out
    g.out = out
    g.stage((entries, list(range(18))), lab / "native/branches")
    g.out = prior
    assert g.load(out / "pin.json") == g.load(teach.out / "pin.json")


def training():
    return [(f"h{h}b{b}", 7620000 + 10 * h + b, 16) for b in range(8) for h in range(6)]


def screening():
    return [(f"q{h}", 7620100 + h, 32) for h in range(6)]


def exams():
    return [(f"x{i}", 7620200 + i, 128) for i in range(2)]


def fetch(name):
    return g.load(out / (name + ".gz"))


def generate(batch, prior):
    seen = set(g.load(lab / "excluded.gz"))
    for name, _, _ in prior:
        for r, _ in fetch(name):
            g.mark(seen, bytes.fromhex(r), True)
    for name, seed, n in batch:
        rng = g.Random(seed)
        starts = [bytes(g.fresh(rng, seen, 8 + 8 * (i % 2))[0]).hex() for i in range(n)]
        rows = []
        for j in range(0, n, 16):
            f = lab / f"block-{name}-{j}.gz"
            roots = starts[j : j + 16]
            stamp = g.digest([roots, g.load(out / "pin.json")])
            if not f.exists():
                data = [
                    [r, g.query(r, range(12), binary=lab / "native/branches")]
                    for r in roots
                ]
                g.write(f, [stamp, g.digest(data), data])
            tag, crc, chunk = g.load(f)
            assert (
                tag == stamp
                and g.digest(chunk) == crc
                and roots == [r for r, _ in chunk]
            )
            rows += chunk
        g.write(out / f"{name}.gz", rows)
        print(name, len(rows), flush=True)


if __name__ == "__main__":
    provision()
    generate(training(), [])
