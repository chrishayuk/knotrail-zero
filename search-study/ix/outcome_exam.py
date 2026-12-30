"""Fresh qualification for the locked post-curriculum choices."""

from statistics import mean
from choose_outcomes import (
    test,
    dev,
    pick,
    roster,
    panels,
    methods,
    work,
    read,
    put,
    sha,
    samples,
    play,
    games,
)
from qualify import prove
from report import board, options, move, interval


def summarize():
    truth = []
    for root in read(test / "end.json.gz"):
        b, c = board(root)
        truth.append({m: move(b, c, m) for m in options(b, c)})
    rows = []
    for h, record in enumerate(read(dev / "selection.json")):
        assert record == pick(h)
        scores = games(h, test, 32)
        p = read(test / f"proof-{h}.gz")
        assert p["names"] == ["entry", *methods]
        for (a, z), t in zip(p["rows"], truth, strict=True):
            assert t == dict(zip(a[::2], a[1::2]))
            assert len(z) == 20 and all(
                -1 <= v <= t[m] for m, v in zip(z[::2], z[1::2])
            )
        counts = {
            m: sum(z[2 * i + 1] == 1 for _, z in p["rows"])
            for i, m in enumerate(p["names"])
        }
        stats = {}
        for k, d in [("points", scores), ("wins", counts)]:
            stats[k] = {
                "entry": d["entry"],
                "expectation": mean(d[m] for m in methods),
                "optimistic": max(d[m] for m in methods),
                **{name: d[record[name]] for name in ("pick", "private", "veto")},
            }
        rows.append(stats)
    report = {}
    for k in rows[0]:
        data = {m: [r[k][m] for r in rows] for m in rows[0][k]}
        report[k] = {
            m: dict(
                value=interval(v),
                **{
                    n: interval([x - y for x, y in zip(v, data[n])])
                    for n in ("entry", "expectation", "private")
                },
            )
            for m, v in data.items()
        }
    put(test / "summary.json", dict(rows=rows, report=report))
    for k, r in report.items():
        for m, v in r.items():
            print(k, m, v["value"][0], v["expectation"], v["entry"])


if __name__ == "__main__":
    lock = read(dev / "lock.json")
    assert len(lock) == 25 and all(
        sha((dev / f).read_bytes()) == v for f, v in lock.items()
    )
    seen = panels()
    for h in range(12):
        assert read(dev / f"o-{h}.gz") == samples(False, 16, 93001000 + h, seen)
    test.mkdir(exist_ok=True)
    put(test / "end.json.gz", samples(True, 512, 93000001, seen))
    costs = []
    for h in range(12):
        rows = samples(False, 32, 93002000 + h, seen)
        put(test / f"o-{h}.gz", rows)
        f = work / f"follow-{h}.json"
        if not f.exists():
            items = roster(h)
            put(
                f,
                dict(
                    proof=prove(h, items, test),
                    games=play(h, items, test, rows, list(items), 93020000 + 64 * h),
                ),
            )
        costs.append(read(f))
        print(h, flush=True)
    if not (test / "cpu.json").exists():
        put(test / "cpu.json", costs)
    summarize()
