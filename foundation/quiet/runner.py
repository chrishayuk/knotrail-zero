from qbase import *
sys.path.insert(0,str(Q))
from persist import command, exe
from play import index_program, recognise, choose_step, follow
from contextlib import contextmanager
import functools

modes3 = ["combined", "quiet", "force", "repeat"]


@contextmanager
def reopen(h):
    db = X / f"{h}.db"
    rec = getq(f"graph{h}")
    pin = rec["pin"]
    e = command("export", db, pin)
    prog = e["quiet"]
    assert (
        digest({k: prog[k] for k in ["rules", "strategy"]})
        == rec["manifest"]["structure"]
    )
    ix = index_program(prog)
    f = Forest(e["models"]["old"])
    with pipe([exe, "base", db, pin]) as raw:

        @functools.lru_cache(65536)
        def lookup(p):
            hits = recognise(ix, p)
            z = f.scores(p)
            a = choose(z, int(raw(p)[0]), e["plan"]["fallback"])
            return hits, a, z, mask(p.encode())

        yield prog, lookup
        lookup.cache_clear()


if __name__ == "__main__":
    for h in range(6):
        with reopen(h) as (g, lookup):
            for i, (p, a, n, k, s, d) in enumerate(getq("proof" + str(h))):
                hits, m, _, _ = lookup(p)
                assert (i, False) in hits and a == m
            print(h, "source parity")
