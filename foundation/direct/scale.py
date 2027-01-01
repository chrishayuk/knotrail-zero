"""Internal paired budget control with fixed roots. No external play."""

from freeze import *
from collections import Counter

sys.path.insert(0, "foundation/rc2")
from results import ci


def extension():
    old = read(R / "fit0.gz")
    bank = old["records"]
    original = bank[0]["definition"]
    assert original["tape"] == sha(U / "deep0.txt")
    teaching = U / "extra.txt"
    bank[0]["definition"] = dict(
        source=program(),
        teacher=[16384, 12],
        fixed=original,
        relabel=sha(B / "relabel.cpp"),
        tape=sha(teaching),
    )
    spec = (U / "extra").read_text().splitlines(keepends=True)
    assert len(spec) == 221
    for j, row in enumerate(bank[1:-1]):
        row["definition"]["program"] = "".join(spec[20 * j : 20 * j + 20])
    gate = bank[-1]
    gate["definition"] = dict(
        guard=1, threshold=5000, references=[sha(U / "extra")], inherited=old["pin"]
    )
    gate["checks"] = []
    gate["reason"] = "fixed threshold inherited from rehearsal, scale diagnostic only"
    view = reopen_view(bank)
    save(R / "scale-fit.gz", dict(pin=view["pin"], records=bank))
    return open_player(view, 0)


def top(s):
    line, *vals = s.split()
    vals = list(map(int, vals))
    return line, {j for j, y in enumerate(vals) if y == max(vals)}


if __name__ == "__main__":
    baseline = frozen(0)
    challenger = extension()
    change = Counter()
    for a, b in zip(
        (U / "deep0.txt").read_text().splitlines(),
        (U / "extra.txt").read_text().splitlines(),
        strict=True,
    ):
        p, x = top(a)
        q, y = top(b)
        assert p == q
        change["positions"] += 1
        change["disjoint"] += not (x & y)
        change["same"] += x == y
    dev = read(R / "dev.gz")
    roots = starts(
        256,
        981990,
        dev + sum([read(R / f"{n}.gz")["roots"] for n in ("hold", "native")], []),
    )
    logs = [
        games(dev, challenger),
        games(roots, baseline),
        games(roots, challenger),
        games(roots, challenger, baseline),
    ]
    a, b, c, d = map(points, logs)
    diff = ci([i - j for i, j in zip(c, b)])
    print(change, ci(a), ci(b), ci(c), ci(d), diff)
    save(R / "scale.gz", dict(roots=roots, logs=logs, change=change, diff=diff))
