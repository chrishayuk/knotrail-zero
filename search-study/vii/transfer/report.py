"""Independent match and legal action audit, paired history contrasts and skill turnover."""

import sys
from functools import lru_cache
from statistics import mean
from fit import read, put, dest, sha, schedules
from promote import methods, route
from replay import board
from panel import apply, options
from score import move
from measure import interval


def audit(p, n):
    folder = dest / p
    assert len(read(dest / f"{p}-lock.json")) == n * (4 if p == "w" else 10)
    for name, d in read(dest / f"{p}-lock.json").items():
        assert sha((dest / name).read_bytes()) == d
    truth = []
    for root in read(folder / "end.json.gz"):
        b, c = board(root)
        truth.append({m: move(b, c, m) for m in options(b, c)})
    assert len(truth) == 512
    results = []
    for h in range(n):
        starts = [board(r) for r in read(folder / f"o-{h}.gz")]
        assert len(starts) == 64

        @lru_cache(None)
        def finish(i, s):
            b, c = starts[i]
            assert c == "B"
            b = list(b)
            for t, m in enumerate(bytes.fromhex(s)):
                apply(b, "BW"[t % 2], m)
            assert all(not options(b, s) for s in "BW")
            return b.count("B") - b.count("W")

        games = read(folder / f"games-{h}.gz")
        assert len(games["rows"]) == 128
        margins = {
            m: [
                finish(i // 2, row[j]) * (-1) ** (i % 2)
                for i, row in enumerate(games["rows"])
            ]
            for j, m in enumerate(games["names"])
        }
        finish.cache_clear()
        proof = read(folder / f"proof-{h}.gz")
        assert proof["names"] == ["entry"] + games["names"]
        for tr, (a, z) in zip(truth, proof["rows"], strict=True):
            assert dict(zip(a[::2], a[1::2], strict=True)) == tr
            assert len(z) == 2 * len(proof["names"])
            assert all(-1 <= v <= tr[m] for m, v in zip(z[::2], z[1::2], strict=True))
        results.append(margins)
        print("audited", p, h, flush=True)
    put(folder / "margins.gz", results)


def promotion(h, m):
    hist = read(dest / f"r-{h}-{m}.gz")["hist"]
    reopened = {tuple(pair[:2]) for pair in route(h, "flat", 1, hist[1])[:16]}
    before = {tuple(t[:2]) for t in hist[1]["offer"]}
    assert len(reopened) == 16 and not (before & reopened)
    selected = []
    for j in (1, 2, 3):
        menu = route(h, m, j, hist[1])
        if m != "ordinary":
            assert [pair[:2] for pair in menu] == [
                pair[:2] for pair in route(h, "flat", j, hist[1])
            ]
        for a, b, g, w in hist[j + 1]["offer"]:
            if (a, b) in reopened:
                selected.append((a, b, g, hist[j + 1]["selected"] != 99))
    active = [t for t in hist[-1]["terms"] if t[0] < 4000 and t[3] >= 0]
    assert len(active) == sum(g >= 0 and ok for a, b, g, ok in selected)
    return dict(
        tried=len(selected),
        accepted=sum(ok for a, b, g, ok in selected),
        gated=len(active),
        distinct=len({(t[1], t[2]) for t in active}),
        nonzero=sum(t[-1] != 0 for t in active),
    )


def analyse(p, n):
    folder = dest / p
    margins = read(folder / "margins.gz")
    table = {}
    for h, rows in enumerate(margins):
        pr = read(folder / f"proof-{h}.gz")
        wins = {
            m: {i for i, (_, z) in enumerate(pr["rows"]) if z[2 * j + 1] == 1}
            for j, m in enumerate(pr["names"])
        }
        entry = wins["entry"]
        reference = "none.off" if p == "w" else "flat"
        for j, m in enumerate(pr["names"]):
            measures = table.setdefault(m, [])
            other = reference if p == "w" or m + "-" not in wins else m + "-"
            k = 2 * pr["names"].index(other)
            correct = changed = better = worse = 0
            for a, z in pr["rows"]:
                tr = dict(zip(a[::2], a[1::2]))
                mine = tr[z[2 * j]]
                correct += mine == max(tr.values())
                changed += z[k] != z[2 * j]
                better += mine > tr[z[k]]
                worse += mine < tr[z[k]]
            d = dict(
                optimal=correct,
                wins=len(wins[m]),
                retained=len(wins[m] & entry),
                lost=len(entry - wins[m]),
                gained=len(wins[m] - entry),
                changed=changed,
                better=better,
                worse=worse,
            )
            if m != "entry":
                d["score"] = mean((1 + (v > 0) - (v < 0)) / 2 for v in rows[m])
                if p == "r" and m in methods:
                    d.update(promotion(h, m))
            measures.append(d)
    stats = {
        m: {
            k: interval([x[k] for x in data], 100 if k == "score" else 1)
            for k in data[0]
        }
        for m, data in table.items()
    }
    contrasts = {}

    def contrast(a, b, c=None, d=None):
        def delta(h):
            return (
                table[a][h]["score"]
                - table[b][h]["score"]
                - (table[c][h]["score"] - table[d][h]["score"] if c else 0)
            )

        name = " vs ".join([a, b] + ([c, d] if c else []))
        x = [delta(h) for h in range(n)]
        group = dict(
            paired=interval(x, 100), ahead=sum(v > 0 for v in x), ties=x.count(0)
        )
        if n == 36:
            group.update(high=interval(x[:18], 100), low=interval(x[18:], 100))
        contrasts[name] = group

    if p == "w":
        for m in schedules:
            contrast(m + ".on", m + ".off")
        for m in ["taper", "abrupt", "full"]:
            contrast(m + ".off", "none.off")
        contrast("taper.off", "abrupt.off")
        contrast("taper.off", "full.on")
        contrast("full.on", "full.off", "none.on", "none.off")
    else:
        contrast("flat", "ordinary")
        for m in methods[2:]:
            contrast(m, "flat")
            contrast(m, "ordinary")
            contrast(m, m + "-")
            contrast(m + "-", "flat")
            contrast(m + "+", "flat")
            contrast(m, m + "-", m + "+", "flat")
            if m != "random":
                contrast(m, "random")
    put(folder / "per-history.gz", table)
    put(folder / "summary.json", dict(measures=stats, contrasts=contrasts))
    for m, data in stats.items():
        print(m, {k: round(v[0], 3) for k, v in data.items()})
    for k, v in contrasts.items():
        print(k, v["paired"])


if __name__ == "__main__":
    for study in sys.argv[1:]:
        assert study in ("w", "r")
        size = 36 if study == "w" else 12
        audit(study, size)
        analyse(study, size)
