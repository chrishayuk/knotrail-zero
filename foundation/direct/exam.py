"""Fixed chronology. No teaching module used by the match loop."""

from freeze import *
from contextlib import nullcontext

sys.path.insert(0, "foundation/rc2")
from results import ci

PANELS = ["hold", "native", "first", "second"]


def estimate(data):
    scores = list(map(points, data[:6]))
    return dict(
        build=ci(scores[0]),
        panel=ci(map(mean, zip(*scores))),
        fit=ci(map(mean, scores)),
        history=list(map(mean, scores)),
    )


def run(stage, seed):
    assert stage in PANELS
    seen = read(R / "dev.gz")
    for key in PANELS[: PANELS.index(stage)]:
        x = read(R / f"{key}.gz")
        seen += x["roots"]
        if key in ["hold", "native"]:
            stats = estimate(x["games"])
            assert min(stats["panel"][0], stats["build"][0]) > 50
    trial = starts(256 if stage in ["hold", "native"] else 512, seed, seen)
    models = [frozen(i) for i in range(6)]
    ref = lambda line, s: base(s)
    if stage == "hold":
        ctx = nullcontext(None)
    else:
        from examine import rival

        ctx = rival()
    with ctx as net:
        foe = (
            ref
            if net is None
            else lambda line, s: max(moves(s), key=net(line).__getitem__)
        )
        data = [games(trial, f, foe) for f in models + [ref]]
    print(stage, estimate(data), ci(points(data[6])), flush=True)
    save(R / f"{stage}.gz", dict(seed=seed, roots=trial, games=data))


if __name__ == "__main__":
    run(sys.argv[2], int(sys.argv[3]))
