from freeze import *

sys.path.insert(0, str(ar.quiet))
from examine import fresh, openings
from link import Join, decide, dispatch
from direct import grade, compile_policy, select
from functools import lru_cache
import base as lab


def sample():
    extra = (
        getq("roots")
        + getq("rep")
        + getq("starts")
        + lab.earlier("roots")
        + lab.earlier("starts")
    )
    roots = fresh(8192, 431082, extra)
    lab.save("roots", roots)
    lab.save("starts", openings(extra + roots))


def game(p, seat, k, at):
    start = len(p)
    s = replay(pack(p))
    t = None
    log = []
    while moves(s):
        a, opts, hits, flags = at(p)
        if len(p) % 2 == seat:
            b, t = opts[k] if t is None else dispatch(t, int(p[-1]), flags)
            log.append([a, t])
        else:
            b = a
        assert b in moves(s)
        p += str(b)
        s = play(s, b)
    return [p[start:], margin(s) * (-1) ** (seat + len(p)), log]


def run(h):
    db = folder / f"{h}.db"
    receipt = lab.get(f"graph{h}")
    pin = receipt["pin"]
    e = command("export", db, pin)
    program = e["roles"]
    assert (
        digest({k: v for k, v in program.items() if k != "edges"})
        == receipt["manifest"]["structure"]
    )
    assert program["edges"] == receipt["edges"]
    m = Join(program)
    policy = compile_policy(program)
    s = Forest(e["models"]["old"])
    with pipe([exe, "base", db, pin]) as raw:

        @lru_cache(65536)
        def at(p):
            z = s.scores(p)
            a = choose(z, int(raw(p)[0]), e["plan"]["fallback"])
            flags = mask(p.encode())
            rows = m(p, a)
            opts = [decide(rows, k, a, z, flags) for k in range(5)]
            gated, ps = grade(policy, p, a, flags)
            fixed = select(a, ps, [0] * 4) if ps else gated
            forced = select(a, ps, [-(10**12)] * 4) if ps else gated
            opts.extend((b, None) for b in gated + fixed + forced)
            return a, opts, rows, flags

        actions = []
        for p in lab.get("roots"):
            a, opts, hits, flags = at(p)
            actions.append([a, [b for b, _ in opts], hits])
        lab.save(f"actions{h}", actions)
        print(
            h,
            "differences",
            [sum(z[k] != a for a, z, _ in actions) for k in range(17)],
            flush=True,
        )
        gs = []
        starts = lab.get("starts")
        for k in range(13):
            gs.append([[game(p, seat, k, at) for seat in (0, 1)] for p in starts])
        lab.save(f"games{h}", json.loads(json.dumps(gs)))
        print(h, "complete", at.cache_info(), flush=True)


if __name__ == "__main__":
    if "sample" in sys.argv:
        sample()
    else:
        for h in range(6):
            run(h)
