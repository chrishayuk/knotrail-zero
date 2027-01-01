"""Every accepted single-policy revision plays the same opening pairs."""

from base import lab, dest, check_load, digest, load, write, candidate, exclusion, mark
from direct_fit import offer
from world import moves, advance, outcome, ask
from collect import fresh
from evidence import direct
from functools import lru_cache
from random import Random


@lru_cache(maxsize=150000)
def choice(b, p):
    a, x, y = offer(b, p)
    assert a[0] == direct("o", b, p, 0)
    return a, x


def play(p, b, seat, model, other, archive, once=False):
    changes = 0
    while legal := moves("o", b):
        if len(legal) == 1:
            m = legal[0]
        elif len(p) % 2 != seat:
            m = direct("o", b, p, other)
        elif 16 <= b.count(".") <= 40 and not (once and changes):
            a, x = choice(b, p)
            archive[bytes(p).hex()] = (a, x)
            switch = candidate(model, x)
            changes += switch
            m = a[switch]
        else:
            m = direct("o", b, p, 0)
        assert m in legal
        b = advance("o", b, m)
        p += (m,)
    score = outcome("o", b) * (-1) ** (len(p) + seat)
    line = bytes(p).hex()
    assert int(ask(["work/cup/audit"], "o " + line)) == score * (-1) ** seat
    return line, score, changes


def run(j, seen, fits):
    rng = Random(352781 + j)
    panel = [fresh(rng, seen, 8 + 8 * (i % 2)) for i in range(64)]
    archive = {}
    games = {}
    stages = {}
    for h, fit in fits.items():
        entries = fit["model"]["entries"]
        prefixes = [0] + [i + 1 for i, e in enumerate(entries) if e["accepted"]]
        stages[h] = []
        for i in prefixes:
            # Rejected offers retain their indices but have no effect.
            model = dict(entries=entries[:i])
            ids = []
            for other in [0, 1]:
                k = digest([model, other])
                ids.append(k)
                if k in games:
                    continue
                check_load()
                f = lab / f"game-{j}-{k}.gz"
                if not f.exists():
                    receipt = {}
                    pairs = [
                        [play(p, b, s, model, other, receipt) for s in [0, 1]]
                        for p, b in panel
                    ]
                    write(
                        f,
                        dict(
                            pairs=pairs,
                            archive=receipt,
                            roots=digest([p for p, b in panel]),
                        ),
                    )
                r = load(f)
                assert r["roots"] == digest([p for p, b in panel])
                games[k] = r["pairs"]
                archive.update(r["archive"])
            stages[h].append((i, ids))
        print("match panel", j, h, prefixes, flush=True)
    write(
        dest / f"matches{j}.gz",
        dict(games=games, offers=archive, roots=[p for p, b in panel], stages=stages),
    )


if __name__ == "__main__":
    fits = load(dest / "solo.gz")
    assert len(fits) == 6 and load(dest / "solo-seal.json") == {
        k: digest(v) for k, v in fits.items()
    }
    seen = exclusion()
    for rows in load(dest / "solo-lessons.gz").values():
        for r in rows:
            mark(seen, bytes.fromhex(r["id"]), True)
    for j in range(2):
        run(j, seen, fits)
