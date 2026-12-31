"""Post hoc. Compare each stage against the same WDL labels. No learning or selection."""

from students import *

sys.path.insert(0, str(T))
from paths import timeline
from collections import Counter


def review():
    rows = timeline()
    engine.score_actions.argtypes = engine.guarded.argtypes
    engine.score_actions.restype = None
    all_actions = []
    for h in range(6):
        path = model(h, "deep")
        pin = read(O / f"graphs{h}.gz")["deep"]["pin"]
        f = Forest(call("export", path, pin)["models"]["old"])
        pre = []
        for (p, *_), m in zip(rows, read(O / f"replay{h}.gz")["deep"], strict=True):
            z = (num * 7)()
            engine.score_actions(f.p, p.encode(), z)
            a, b = best(z)
            pre.append([a, b, best(f.scores(p))[0], m])
        all_actions.append(pre)
    write(O / "routes.gz", all_actions)


def repeat():
    # Independently seeded rechecks for ambiguous Guided targets. No exam answer
    # used to trigger a repeat or to decide which action to prefer.
    from distil import mask, guided
    import report

    tests = []
    with pipe([H / "guide"]) as ask, pipe([H / "search"]) as query:
        for i, g, _ in read(O / "signals.gz"):
            p = unpack(report.exam[i][0])
            m = mask(p.encode())
            opts = [a for a in range(7) if m >> a & 1]
            stats = Counter()
            raw = guided(ask, [p, report.actions["direct"][i], opts], stats)
            assert raw == g[1]
            if stats["repeat"]:
                scores = [
                    list(map(int, query(f"10 {salt} {p}")))[:7] for salt in (11, 12, 13)
                ]
                tests.append([i, scores])
    write(O / "rechecks.gz", tests)


if __name__ == "__main__":
    review()
    repeat()
