"""Audit coverage, coefficient identities on every new root and game legality."""

from statistics import mean, median
from paired import dest, read, policies, excluded, samples, matches, summarise
from examine import batch
from menu_audit import report


def verify():
    seen = excluded()
    assert len(seen) == 428418
    actions = 0
    terms = []
    for h in range(36):
        start = read(dest / f"o-{h}.gz")
        assert start == samples(False, 128, 67001001 + h, seen)
        players = policies(h)
        raw, _ = batch(h, players, "scores", [(x, y) for _, x, y in start])
        assert len(raw) == 128
        for row in raw:
            vals = list(map(int, row.split()))[1:]
            assert len(vals) % len(players) == 0
            for i in range(0, len(vals), len(players)):
                a = dict(zip(players, vals[i : i + len(players)], strict=True))
                assert a["P+"] - a["P"] == a["C"] - a["C-"]
                actions += 1
        p, c = [{tuple(t[1:3]) for t in players[m] if t[0] >= 1200} for m in ["P", "C"]]
        terms.append([len(p), len(c), len(p & c)])
    print("tested candidate score identities", actions)
    print(
        "mean distinct new addresses P, C, shared",
        [mean(x) for x in zip(*terms, strict=True)],
    )
    matches(dest, 36)
    for fresh in (False, True):
        summarise(fresh)
    report()
    rows = read(dest / "certified.json")
    assert len(rows) == 14 and not any(t["selected"] for t in rows)
    print(
        "median rank, median number of teaching positions with action variation",
        median(r["best_rank"] for r in rows),
        median(r["counts"][1] for r in rows),
    )


if __name__ == "__main__":
    verify()
