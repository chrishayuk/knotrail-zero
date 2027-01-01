"""Exploratory after observing delayed wins. All-reply assessment only."""

from playback import *
from functools import lru_cache
from audit8 import finishes


def run(h):
    db = path(h, "fragment")
    pin = read(L / f"fragment{h}.gz")["pin"]
    exp = command("export", db, pin)
    keys = addresses(exp["fragment"])
    f = Forest(exp["models"]["old"])
    data = read(L / "transfer.gz")
    cases = read(L / "tactical.json")["cases"]
    observed = read(L / "execution.gz")[h]["observed"]
    with pipe([fragment, "base", db, pin]) as base:

        @lru_cache(16384)
        def act(p, first):
            a = choose(f.scores(p), int(base(p)[0]), exp["plan"]["fallback"])
            if first and mask(p.encode()) & 128:
                return a
            return proposals(a, active(p, keys))

        full = []
        for j, item in enumerate(cases):
            p = item["line"]
            if item["choices"][h] == item["old"]:
                full.append(None)
                continue
            trace = {}
            leaves = Counter()

            def visit(q):
                if win(q) or len(q) == 42:
                    leaves[
                        (
                            str(len(q) - len(p))
                            if win(q) and (len(q) - len(p)) % 2
                            else "failure"
                        )
                    ] += 1
                    return
                if len(trace) >= 25000:
                    raise RuntimeError("bound reached")
                if len(q) % 2 != len(p) % 2:
                    for m in legal(q):
                        visit(q + m)
                else:
                    move = act(q, False)
                    trace[q] = move
                    visit(q + str(move))

            visit(p)
            assert observed[j]["plays"].items() <= trace.items()
            full.append(dict(leaves=dict(leaves), plays=trace))
        guarded = {}
        for j, hits, choices in data["matches"]:
            if not any(tuple(k) in keys for _, k in hits):
                continue
            p = data["roots"][j]
            assert act(p, True) == choices[h]
            guarded[p] = lines_for(lambda q: act(q, True), p)
        write(L / f"suffix{h}.gz", dict(full=full, guarded=guarded))
        print(
            h,
            [x and x["leaves"] for x in full],
            len(guarded),
            sum(r["complete"] for r in guarded.values()),
            flush=True,
        )


if __name__ == "__main__":
    for h in range(6):
        run(h)
