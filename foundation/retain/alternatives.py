"""Train a comparator on unused actions, then train permission separately."""

from learn_adapter import check_load, res, lab, train, load, write, candidate, digest
from local_view import pair_view, propose
from world import moves, advance, continuation, replay, key, play, result
from evidence import initial, direct, file, remember
from random import Random
from pathlib import Path


def exclude():
    seen, blocked = initial("c")
    for h in range(6):
        for j in range(24):
            remember("c", seen, load(file("c", h, j)))
    for j in range(2):
        for p in load(Path(f"work/night/c{j}-panel.json"))["ends"]:
            seen.add(key("c", replay("c", p)))
    blocked.add(key("c", replay("c", [int(c) - 1 for c in "416132"])))
    return seen, blocked


def draw(rng, seen, blocked, n):
    while True:
        p = ()
        b = (0, 0)
        for j in range(n):
            opts = [a for a in moves("c", b) if result(play(b, a)) is None]
            if not opts:
                break
            a = rng.choice(opts)
            p += (a,)
            b = advance("c", b, a)
            if j == 5 and key("c", b) in blocked:
                break
        else:
            k = key("c", b)
            if k not in seen and len(moves("c", b)) >= 2:
                seen.add(k)
                return p, b


def teach(h, rng, seen, blocked, rank):
    rows = []
    while len(rows) < 768:
        p, b = draw(rng, seen, blocked, rng.randrange(21, 36))
        src = [direct("c", b, p, i) for i in range(2)]
        others = sorted(set(moves("c", b)) - set(src))
        if rank is None:
            if len(others) < 2:
                continue
            a, c = rng.sample(others, 2)
        else:
            if not others:
                continue
            c = propose(
                b,
                src,
                moves("c", b),
                rank,
                None,
                lambda m, x: candidate(m, x) if m else 0,
            )[0]
            a = src[0]
        y = []
        for k in range(6):
            seed = rng.getrandbits(64)
            y.extend(continuation("c", b, p, m, k, seed) for m in (a, c))
        rows.append(
            dict(
                id=bytes(p).hex(),
                actions=[a, c],
                features=pair_view(b, a, c),
                outcomes=y,
            )
        )
    return rows


if __name__ == "__main__":
    seen, blocked = exclude()
    fits = {}
    lessons = {}
    for h in range(6):
        rank = None
        for j, role in enumerate(("rank", "permit")):
            check_load()
            path = lab / f"teach-c{h}-{role}.gz"
            if path.exists():
                rows = load(path)
                remember("c", seen, rows)
            else:
                rows = teach(h, Random(781230 + h * 100 + j), seen, blocked, rank)
                write(path, rows)
            name = str(h) + role
            lessons[name] = rows
            fits[name] = train("c", h, role, rows)
            rank = fits[name]["model"]
    write(res / "c-lessons.gz", lessons)
    write(res / "c-fits.gz", fits)
    write(res / "c-seal.json", {k: digest(v) for k, v in fits.items()})
