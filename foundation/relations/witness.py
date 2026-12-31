from compete import *
from check import legal, win
import tempfile, shutil
import base as lab


def witness(h, i, cuts):
    pin = lab.get(f"graph{h}")["pin"]
    db = folder / f"{h}.db"
    full = command("export", db, pin)
    z = Forest(full["models"]["old"])
    p = lab.get("roots")[i]
    with pipe([exe, "base", db, pin]) as raw:

        @lru_cache(None)
        def student(q):
            return choose(z.scores(q), int(raw(q)[0]), full["plan"]["fallback"])

        fail = lab.get("versus")[str(i)][1]
        assert fail.startswith(p)
        for j in range(len(p), len(fail)):
            assert not win(fail[:j]) and fail[j] in legal(fail[:j])
            if (j - len(p)) % 2 == 0:
                assert int(fail[j]) == student(fail[:j])
        assert len(fail) == 42 or (win(fail) and not (len(fail) - len(p)) % 2)

        def test(g):
            a = student(p)
            m = Join(g)
            b, t = decide(m(p, a), 0, a, z.scores(p), mask(p.encode()))
            if not t:
                return [b, [], []]
            leaves = []
            route = []

            def go(q, t):
                if win(q):
                    leaves.append(q[len(p) :])
                    return
                assert t and legal(q)
                for v in legal(q):
                    x = q + v
                    assert not win(x)
                    j, u = dispatch(t, int(v), mask(x.encode()))
                    assert str(j) in legal(x)
                    if len(q) == len(p) + 1:
                        route.append(
                            [
                                int(v),
                                j,
                                next((r[5] for r in t if r[6] >> int(v) & 1), -1),
                            ]
                        )
                    go(x + str(j), u)

            go(p + str(b), t)
            return [b, route, leaves]

        basecase = test(full["roles"])
        print("on", basecase[:2], len(basecase[-1]), flush=True)
        result = {}
        with tempfile.TemporaryDirectory(dir=folder) as td:
            for j in cuts:
                dst = Path(td) / str(j)
                shutil.copyfile(db, dst)
                for packfile in folder.glob(db.name + ".*.pack"):
                    shutil.copyfile(packfile, str(dst) + packfile.name[len(db.name) :])
                rev = command(
                    "mutate",
                    dst,
                    pin,
                    dict(kind="remove", id=full["roles"]["edges"][j]),
                )["pin"]
                newer = command("export", dst, rev)
                assert newer["models"] == full["models"]
                g = newer["roles"]
                assert g["rules"] == full["roles"]["rules"] and not g["edges"][j]
                off = test(g)
                history = command("history", dst, pin)
                assert history == full and test(history["roles"]) == basecase
                result[str(j)] = dict(revision=rev, off=off)
                print(j, off[:2])
        lab.save(
            "witness" + str(i),
            dict(
                i=i,
                h=h,
                p=p,
                a=student(p),
                fail=fail,
                pin=pin,
                live=basecase,
                cuts=result,
            ),
        )


if __name__ == "__main__":
    witness(3, 3289, [0, 1, 3, 16])
    witness(0, 4871, [0, 3, 9, 12])
