"""No simulation or assessment labels. Test every sealed Direct history."""

from common import load, write, out
from repair_exam import sealed, observe
from world import moves, advance, outcome, ask
from qualification import root_board, candidate
from evidence import direct

arms = ("neutral", "strict", "commit", "renew", "two", "release", "reverse", "repairs")


def play(p, models, arm, seat):
    b = root_board("o", p)
    chosen = None
    age = 0
    while ms := moves("o", b):
        if ms == (64,):
            a = 64
        elif len(p) % 2 != seat or (
            arm not in ("neutral", "strict") and b.count(".") > 6
        ):
            a = direct("o", b, p, 0)
        else:
            offers, x = observe(b, p)
            if arm in ("neutral", "strict"):
                chosen = int(offers[0] != offers[1] and candidate(models[arm], x))
            elif chosen is None or arm == "renew" or (arm == "two" and age == 2):
                chosen = candidate(
                    models["repair" if arm == "repairs" else "relative"], x
                )
                age = 0
            elif arm in ("release", "reverse") and chosen and candidate(models[arm], x):
                chosen = 0
            age += 1
            a = offers[chosen]
        b = advance("o", b, a)
        p += (a,)
    line = bytes(p).hex()
    value = outcome("o", b) * (-1) ** (len(p) + seat)
    assert int(ask(["work/cup/audit"], "o " + line)) == value * (-1) ** seat
    return line, value


if __name__ == "__main__":
    fits = sealed()
    for h in range(6):
        models = {
            name.split("-")[1]: v
            for name, v in fits.items()
            if name.startswith(f"{h}-")
        }
        for arm in arms:
            file = out / f"direct-{arm}-{h}.gz"
            if file.exists():
                assert len(load(file)) == 128
                continue
            pairs = []
            for j in range(128):
                p = tuple(load(out / f"game-commit-{j}.gz")["root"])
                pairs.append([play(p, models, arm, seat) for seat in (0, 1)])
            write(file, pairs)
        print("completed", h)
