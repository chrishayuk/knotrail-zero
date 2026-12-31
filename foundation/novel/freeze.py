"""Pre-exam experimental materialisation. Only acquired trial grants can supply parents."""

from game import *
from model import proposal, ports
import tempfile, sys

sys.path.insert(0, "foundation/alpha")
from consumer import reopen, use

sys.path.insert(0, "foundation/invent")
from learn import triples, run, same


def edit_episode(h, j, spec, i):
    labels = [0] * 16
    roots = read(out / f"roots{h}.gz")[j]
    tapes = read(out / f"tapes{h}-{j}.gz")["withParent"]
    for n in range(768, 1056):
        s = replay(bytes.fromhex(roots[n]))
        a = direct(s)
        m = proposal(s, spec)

        def score(x):
            return sum(sign(v) for _, v in tapes[n][moves(s).index(x)])

        slot = triples.index(tuple(ports(s, m)))
        labels[int(n >= 960) * 8 + slot] += score(m) - score(a)
    return dict(
        vocabulary="zero_mux",
        cue=1,
        salt=i,
        shared=True,
        inputs=triples * 2,
        labels=labels,
    )


def freeze(folder):
    fits = []
    episodes = []
    for h in range(6):
        archive = read(out / f"history{h}.gz")
        view = reopen(folder / f"reopen{h}", archive["records"])
        assert view == archive["view"]
        stages = archive["stages"]
        main = [
            use(r, r["scope"])["trial"]["spec"] if r["execute"] else None
            for r in view["rows"]
        ]
        fits.append(dict(main=main))
        d = fits[-1]
        for key in ["linear", "fixed", "random", "sham", "scratch"]:
            d[key] = [r[key]["spec"] if r[key]["accepted"] else None for r in stages]
        d["permanent"] = [
            r["main"]["spec"] if r["main"]["private"][0] > 0 else None for r in stages
        ]
        d["restricted"] = [dict(restrict=m) if m else None for m in main]
        d["early"] = main[:2] + [None]
        d["first"] = main[:1] + [None, None]
        d["middle"] = [None, main[1], None]
        d["child"] = [None, None, main[2]]
        d["noFirst"] = [None, *main[1:]]
        d["noMiddle"] = [main[0], None, main[2]]
        d["freshChild"] = [*main[:2], d["scratch"][2]]
        d["freshParents"] = [*d["scratch"][:2], main[2]]
        for j, r in enumerate(stages):
            episodes.append(edit_episode(h, j, r["main"]["spec"], len(episodes)))
    receipts = {}
    for name, policy, n in [
        ("invent", "fresh", 5),
        ("oneEdit", "fresh", 1),
        ("randomEdit", "random", 1),
    ]:
        receipts[name] = run(folder / name, episodes, policy, n)
        for h, d in enumerate(fits):
            d[name] = [
                (
                    dict(
                        candidate=m,
                        wiring=receipts[name]["episodes"][h * 3 + j]["selected"]
                        or same,
                    )
                    if m
                    else None
                )
                for j, m in enumerate(d["main"])
            ]
        print(name, [z["selected"] for z in receipts[name]["episodes"]])
    for h, d in enumerate(fits):
        rng = Random(929000 + h)
        d["forced"] = [
            (
                dict(
                    candidate=m,
                    wiring=rng.choice(
                        [[0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]]
                    ),
                )
                if m
                else None
            )
            for m in d["main"]
        ]
        d["untouched"] = [
            dict(candidate=m, wiring=same) if m else None for m in d["main"]
        ]
    save(out / "edits.gz", dict(episodes=episodes, receipts=receipts))
    save(out / "frozen.gz", fits)
    print("sealed", digest(fits))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        freeze(Path(d))
