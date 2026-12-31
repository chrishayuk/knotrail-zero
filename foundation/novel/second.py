"""Independent, locked examination. UCT receives no access to any learner."""

from game import *
from exam import simulate, index
from roots import excluded
import subprocess, sys


def panels():
    seen = excluded()

    def mark(p):
        k = sym(replay(bytes.fromhex(p)))
        assert k not in seen
        seen.add(k)

    for h in range(12):
        for group in read(out / f"roots{h}.gz"):
            for p in group:
                mark(p)
    for panel in read(out / "exam.json"):
        for group in panel.values():
            for p in group:
                mark(p)
    for j in range(2):
        rng = Random(928310 + j)
        other = Random(928320 + j)
        yield dict(
            ends=[sample(rng, 54, seen) for i in range(256)],
            starts=[sample(rng, 8 + 8 * (i % 2), seen) for i in range(512)],
            uct=[sample(other, 8 + 8 * (i % 2), seen) for i in range(128)],
        )


def run(engine):
    data = read(out / "refits.gz")
    assert (
        digest(data)
        == "667447f1c3b8e2b8a9ba8d371580e758aa353a55671bf1020dea71798220b4ce"
    )
    aliases, bank, stages = index(data)
    save(out / "confirm-index.json", dict(aliases=aliases, bank=bank))
    groups = list(panels())
    save(out / "confirm.json", groups)
    for j, group in enumerate(groups):
        for kind, roots in group.items():
            for k in range(len(roots) // 32):
                file = out / f"new-{kind}{j}-{k}.gz"
                rows = []
                for num, p in enumerate(roots[32 * k : 32 * (k + 1)]):
                    if kind == "ends":
                        rows.append(simulate(p, bank, stages))
                        continue
                    games = []
                    for seat in (0, 1):

                        @lru_cache(None)
                        def uct(s, n):
                            if len(moves(s)) == 1:
                                return moves(s)[0]
                            seed = (
                                928400000
                                + 1000000 * j
                                + 1000 * (32 * k + num)
                                + 100 * seat
                                + n
                            )
                            print(
                                s[0],
                                s[1],
                                "uct",
                                seed,
                                len(p) // 2 + n,
                                300,
                                file=engine.stdin,
                                flush=True,
                            )
                            a, count = map(int, engine.stdout.readline().split())
                            assert a in moves(s) and count == 300
                            return a

                        games.append(
                            simulate(
                                p,
                                bank,
                                stages,
                                True,
                                seat,
                                opponent=uct if kind == "uct" else None,
                            )
                        )
                    rows.append(games)
                save(file, rows)
                print(file.name, digest(rows)[:10], flush=True)


if __name__ == "__main__":
    with subprocess.Popen(
        ["work/othello/zero-othello"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as engine:
        run(engine)
