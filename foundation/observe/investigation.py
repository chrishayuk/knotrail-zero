"""Learn from the first four paired rollouts. Only the last four teach incremental value."""

from lab import g, out, load, offers
from foundation.observe.learn import fit_rows, row, freeze


def readouts(paths):
    base = [z for p, z in paths[::2]]
    other = [z for p, z in paths[1::2]]
    assert len(base) == len(other) == 4
    diffs = [b - a for a, b in zip(base, other)]
    return [int(v) for d in diffs for v in (d > 0, d < 0)] + [
        int(sum(diffs) > 0),
        int(sum(diffs) < 0),
        int(-1 in base),
        int(1 in other),
    ]


def avg(paths):
    assert len(paths) == 8
    return (sum(b for p, b in paths[1::2]) - sum(a for p, a in paths[::2])) / 8


def training(h):
    panel = load("private", h)
    meta = dict(
        pin=g.digest([h, "first-four", g.load(out / "native.json")]),
        permission="one-then-A-test-half",
        arm="correct",
        base=0,
    )
    return meta, [
        dict(row(meta, panel[j][0], seat, readouts(z[5][2:10])), gain=avg(z[5][10:18]))
        for j, seat, z in offers(panel)
    ]


if __name__ == "__main__":
    assert freeze() == g.load(out / "freeze.json")
    results = []
    for h in range(8):
        meta, data = training(h)
        results.append(fit_rows(meta, None, data))
    g.write(out / "investigation.json", results)
    print([r["record"]["selected"] for r in results])
