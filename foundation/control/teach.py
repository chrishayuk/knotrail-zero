"""Use the prior frozen branch engine and receipt format in an isolated directory."""

import sys
from pathlib import Path

sys.path.insert(0, "foundation/permissions")
import generate as g
from seeds import new_programs
from permission_scores import final

out = Path("foundation/control/results")
lab = Path("work/control")
binary = lab / "native/branches"


def panel(k):
    starts = (
        g.load(out / "starts.json")
        + (g.load(out / "extra.json") if k >= 9 else [])
        + (g.load(out / "native-starts.json") if k >= 11 else [])
    )[k]
    pin = g.load(out / "pin.json")
    count = 12 if k < 7 else 18
    rows = []
    for i in range(0, len(starts), 16):
        subset = starts[i : i + 16]
        file = lab / f"{k}-{i}.gz"
        stamp = g.digest([pin, subset, count])
        if not file.exists():
            block = [[r, g.query(r, range(count), binary=binary)] for r in subset]
            g.write(file, [stamp, g.digest(block), block])
        tag, crc, block = g.load(file)
        assert (
            tag == stamp and crc == g.digest(block) and [v[0] for v in block] == subset
        )
        rows.extend(block)
    g.write(out / f"panel{k}.gz", rows)
    print(k, len(rows), flush=True)
    return rows


def programs():
    entries, _ = g.models()
    return [entries[i] for i in final] + new_programs()[1:7]


def extra(follow=False, native=False):
    seen = g.prepare()
    for group in g.load(g.out / "new-lessons.gz").values():
        for r in group:
            g.mark(seen, bytes.fromhex(r["id"]), True)
    for name in ["seed7", "seed8", "feedback9", "feedback10"]:
        for r, _ in g.load(g.out / f"{name}.gz"):
            g.mark(seen, bytes.fromhex(r), True)
    starts = []
    for k, n in enumerate(
        [48] * 6
        + [64, 128, 128]
        + ([128, 128] if follow else [])
        + ([128, 128] if native else [])
    ):
        rng = g.Random(7510601 + k)
        starts.append(
            [bytes(g.fresh(rng, seen, 8 + 8 * (i % 2))[0]).hex() for i in range(n)]
        )
    g.write(out / "starts.json", starts[:9])
    if follow:
        g.write(out / "extra.json", starts[9:11])
        if native:
            g.write(out / "native-starts.json", starts[11:])
        return


if __name__ == "__main__":
    extra()
    entries = programs()
    g.out = out
    g.stage((entries, list(range(18))), binary)
    for k in range(6):
        panel(k)
