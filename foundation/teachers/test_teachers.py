from shared import *
from examine import rival
from collections import Counter

names = ["ten", "deep", "repeat", "guided", "combined", "direct"]


def test():
    roots = fresh(256, 1001201)
    lab = Path(os.getenv("RC2_ARENA", "../foundation-learn/work/long"))
    cpu = Counter()
    assert hashlib.sha256((lab / "cup-c4").read_bytes()).hexdigest() == next(
        a.split()[0]
        for a in Path("foundation/native-clock/inputs.sha256").read_text().splitlines()
        if a.endswith(" cup-c4")
    )
    with rival() as net, pipe([lab / "cup-c4"]) as guide, pipe(
        [H / "search"]
    ) as query, player(V / "museum", (V / "pin").read_text()) as (old, _, _):

        @functools.lru_cache(None)
        def scores(p, d, j):
            *z, n, t = map(int, query(f"{d} {j} {p}"))
            cpu[f"{d}.{j}"] += t
            return z

        @functools.lru_cache(None)
        def choose(k, p):
            if k == "ten":
                return arg(scores(p, 10, 0))
            if k == "deep":
                return arg(scores(p, 12, 0))
            if k == "repeat":
                return arg(
                    [sum(a) for a in zip(*(scores(p, 10, j) for j in (1, 2, 3)))]
                )
            if k == "guided":
                m, n, t = guide(f"1 256 0 0 {p}")
                assert int(n) == 256
                cpu["guided"] += float(t)
                return int(m)
            if k == "combined":
                z = scores(p, 12, 0)
                m = choose("guided", p)
                return m if z[m] >= max(z) - 24 else arg(z)
            if k == "direct":
                return old(p, None)
            assert k == "arena"
            return max(moves(replay(pack(p))), key=net(p).__getitem__)

        def block(tag, items, f):
            path = H / (tag + ".gz")
            check()
            if not path.exists():
                write(path, f(items))
            return read(path)

        rows = {}
        for k in names:
            panel = []
            for i in range(0, 256, 32):
                panel += block(
                    k + str(i),
                    roots[i : i + 32],
                    lambda x: games(
                        x, lambda p, s: choose(k, p), lambda p, s: choose("arena", p)
                    ),
                )
            rows[k] = panel
            print(k, ci(points(panel)), cpu, flush=True)
        write(O / "teacher.gz", dict(roots=roots, games=rows))
        cases = [unpack(a) for a, *_ in read(R / "labels.gz")]
        out = {}
        for k in names + ["arena"]:
            out[k] = sum(
                [
                    block(
                        k + "-class" + str(i),
                        cases[i : i + 512],
                        lambda x: [choose(k, p) for p in x],
                    )
                    for i in range(0, len(cases), 512)
                ],
                [],
            )
            print(k, len(out[k]), cpu, flush=True)
        write(O / "class.gz", out)


if __name__ == "__main__":
    test()
