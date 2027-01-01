"""Do the actual graph-backed choices follow the tactical certificate?"""

from static_test import *
from audit8 import legal, win
import shutil


def lines_for(policy, p):
    record = {}

    def step(q):
        if win(q):
            return len(q) % 2 != len(p) % 2
        if len(q) >= len(p) + 5 or not legal(q):
            return False
        if (len(q) - len(p)) % 2:
            return all([step(q + m) for m in legal(q)])
        m = policy(q)
        assert str(m) in legal(q)
        record[q] = m
        return step(q + str(m))

    return dict(complete=step(p), plays=record)


def play(exp, base, roots):
    keys = addresses(exp["fragment"])
    f = Forest(exp["models"]["old"])

    def policy(q):
        a = choose(f.scores(q), int(base(q)[0]), exp["plan"]["fallback"])
        return proposals(a, active(q, keys))

    return [lines_for(policy, p) for p in roots]


if __name__ == "__main__":
    cases = read(L / "tactical.json")["cases"]
    roots = [c["line"] for c in cases]
    output = []
    for h in range(6):
        db = path(h, "fragment")
        pin = read(L / f"fragment{h}.gz")["pin"]
        source = command("export", db, pin)
        with pipe([fragment, "base", db, pin]) as base:
            observed = play(source, base, roots)
            assert [row["plays"][p] for row, p in zip(observed, roots)] == [
                case["choices"][h] for case in cases
            ]
            print(
                h,
                [row["complete"] for row in observed],
                observed[1]["plays"].get(roots[1] + "45"),
            )
            item = dict(observed=observed)
            if h == 1:
                (edge,) = [
                    r["edge"] for r in source["fragment"] if r["offset"] == [-1, 1]
                ]
                with tempfile.TemporaryDirectory(dir=J) as td:
                    dest = Path(td) / "edit"
                    shutil.copyfile(db, dest)
                    update = command("mutate", dest, pin, dict(id=edge, kind="remove"))
                    ablated = command("export", dest, update["pin"])
                    assert (
                        ablated["models"] == source["models"]
                        and ablated["plan"] == source["plan"]
                    )
                    assert ablated["fragment"] == [
                        r for r in source["fragment"] if r["edge"] != edge
                    ]
                    with pipe([fragment, "base", dest, update["pin"]]) as revised:
                        withdrawal = play(ablated, revised, roots)
                    restored = command("history", dest, pin)
                    assert (
                        restored == source and play(restored, base, roots) == observed
                    )
                    print("without", withdrawal[1]["plays"][roots[1]])
                    item.update(
                        withdrawn=withdrawal, edit=update, edge=edge, restored=pin
                    )
            output.append(item)
    write(L / "execution.gz", output)
