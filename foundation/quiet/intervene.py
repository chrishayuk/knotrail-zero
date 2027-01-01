"""Private cut, restored replay, and downstream policy check after the freeze."""

from runner import *
from audit8 import win, legal
import tempfile, shutil


def continuation(g, f, p):
    visits = {}

    def test(q, t):
        if win(q):
            return (len(q) - len(p)) % 2 == 1
        if len(q) - len(p) >= 11 or not legal(q):
            return False
        if (len(q) - len(p)) % 2:
            return all(test(q + b, t) for b in legal(q))
        if t is None:
            a, u = choose_step(g, *f(q), "combined")
        else:
            a, u = follow(g, t, int(q[-1]))
        visits[q] = a
        return test(q + str(a), u)

    ok = test(p, None)
    return dict(proved=ok, played=visits)


def change(x):
    h, k, p = x["h"], x["k"], x["p"]
    db = X / f"{h}.db"
    rec = getq(f"graph{h}")
    edge, pin = rec["edges"][k], rec["pin"]
    with tempfile.TemporaryDirectory(dir=X) as td, reopen(h) as (g, f):
        dest = Path(td) / "copy"
        shutil.copyfile(db, dest)
        initial = command("export", dest, pin)
        edit = command("mutate", dest, pin, dict(kind="remove", id=edge))
        altered = command("export", dest, edit["pin"])
        restored = command("history", dest, pin)
        assert restored == initial and initial["quiet"] == g
        for key in ["models", "plan"]:
            assert altered[key] == initial[key]
        after = altered["quiet"]
        assert after["strategy"] == g["strategy"]
        for key in ["rules", "edges"]:
            assert after[key] == g[key][:k] + g[key][k + 1 :]
        _, a, z, flags = f(p)

        def act(exp):
            prog = exp["quiet"]
            return choose_step(
                prog, recognise(index_program(prog), p), a, z, flags, "combined"
            )[0]

        moves = list(map(act, [initial, altered, restored]))
        assert moves == [x["new"], x["old"], x["new"]]
        return dict(
            i=x["i"],
            h=h,
            k=k,
            edge=edge,
            pin=pin,
            edit=edit,
            moves=moves,
            check=continuation(g, f, p),
        )


if __name__ == "__main__":
    results = [change(x) for x in getq("response") if x["new"] != x["old"]]
    put("interventions", results)
    for x in results:
        print(x["i"], x["moves"], x["check"]["proved"], len(x["check"]["played"]))
