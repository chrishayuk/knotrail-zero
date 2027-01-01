"""Independent acquisition with the unchanged primary intervention."""

from roots import *
from acquire import learn, reopen, use, tempfile
import sys


def omitted(count):
    seen = excluded()

    def mark(p):
        k = sym(replay(bytes.fromhex(p)))
        assert k not in seen
        seen.add(k)

    for h in range(count):
        for group in read(out / f"roots{h}.gz"):
            for p in group:
                mark(p)
    for panel in read(out / "exam.json"):
        for group in panel.values():
            for p in group:
                mark(p)
    return seen


def run(folder):
    seen = omitted(6)
    fits = []
    for h in range(6, 12):
        rng = Random(928100 + h)
        data = [
            [sample(rng, 60 - e, seen, True) for _ in range(1056)] for e in (2, 4, 6)
        ]
        save(out / f"roots{h}.gz", data)
        if not (out / f"history{h}.gz").exists() or "--check" in sys.argv:
            learn(h, folder)
        history = read(out / f"history{h}.gz")
        cold = reopen(folder / f"confirm{h}", history["records"])
        assert cold == history["view"]
        main = [
            use(r, r["scope"])["trial"]["spec"] if r["execute"] else None
            for r in cold["rows"]
        ]
        arm = dict(main=main)
        for key in ["linear", "random", "fixed", "scratch", "sham"]:
            arm[key] = [
                r[key]["spec"] if r[key]["accepted"] else None
                for r in history["stages"]
            ]
        arm.update(
            freshChild=[*main[:2], arm["scratch"][2]],
            freshParents=[*arm["scratch"][:2], main[2]],
            restricted=[dict(restrict=m) if m else None for m in main],
            early=main[:2] + [None],
            first=main[:1] + [None, None],
            child=[None, None, main[2]],
            noFirst=[None, *main[1:]],
            noMiddle=[main[0], None, main[2]],
            discs=["discs"] * 3,
            mobility=["mobility"] * 3,
            original=read(out / "frozen.gz")[0]["main"],
        )
        fits.append(arm)
    save(out / "refits.gz", fits)
    print(digest(fits))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        run(Path(d))
