"""Independent probes of frozen revisions. The solver is run separately."""

from native import *

sys.path.insert(0, str(ar.quiet))
from examine import fresh, openings
from play import index_program, recognise, choose_step, follow
from contextlib import contextmanager
from functools import lru_cache
import time


@contextmanager
def player_for(h):
    db = folder / f"{h}.db"
    pin = ar.read(f"graph{h}")["pin"]
    e = command("export", db, pin)
    assert (
        digest({k: e["roles"][k] for k in ["clauses", "patterns"]})
        == ar.read(f"graph{h}")["manifest"]["structure"]
    )
    m = Matcher(e["roles"])
    s = Forest(e["models"]["old"])
    g = getq(f"compiled{h}")
    index = index_program(g)
    with pipe([exe, "base", db, pin]) as raw:

        @lru_cache(32768)
        def evaluate(p):
            z = s.scores(p)
            a = choose(z, int(raw(p)[0]), e["plan"]["fallback"])
            flags = mask(p.encode())
            hits = m(p)
            opts = [decide(hits[j], a, z, flags) for j in (0, 4, 1, 2)]
            opts.append(choose_step(g, recognise(index, p), a, z, flags, "combined"))
            return a, opts, hits, z, flags

        yield evaluate, g
        evaluate.cache_clear()


def game(p, seat, mode, f, g):
    start = len(p)
    t = None
    s = replay(pack(p))
    log = []
    while moves(s):
        a, opts, *_ = f(p)
        if len(p) % 2 == seat:
            if t is None:
                b, t = opts[mode]
            elif mode == 4:
                b, t = follow(g, t, int(p[-1]))
            else:
                b, t = continue_plan(t, int(p[-1]))
            log.append([a, t])
        else:
            b = a
        assert b in moves(s)
        p += str(b)
        s = play(s, b)
    return [p[start:], margin(s) * (-1) ** (seat + len(p)), log]


def trial():
    earlier = getq("roots") + getq("rep") + getq("starts")
    roots = fresh(16384, 7180212, earlier)
    starts = openings(earlier + roots)
    ar.record("roots", roots)
    ar.record("starts", starts)
    for h in range(6):
        check()
        with player_for(h) as (f, g):
            for key, ps in [("actions", roots), ("scope", getq("roots"))]:
                records = []
                for p in ps:
                    a, opts, hits, z, flags = f(p)
                    records.append([a, [x[0] for x in opts], hits if any(hits) else []])
                ar.record(key + str(h), json.loads(json.dumps(records)))
                print(
                    key,
                    h,
                    [sum(v[j] != a for a, v, _ in records) for j in range(5)],
                    flush=True,
                )
            matches = []
            for j in range(5):
                matches.append(
                    [[game(p, seat, j, f, g) for seat in (0, 1)] for p in starts]
                )
            ar.record(f"games{h}", json.loads(json.dumps(matches)))
            print("games", h, [mean(points(v)) for v in matches], flush=True)


if __name__ == "__main__":
    trial()
