"""Single fixed history. Paired opening uncertainty and independent exact checks."""

from statistics import mean, stdev
from math import sqrt
from replicate import rep, exclude, reserve, read, put, source, cpu
from timing import folder, models
from inputs import key, samples, board, options, out
from branches import arena, finish
from examine import prove
from score import move

dest = out / "exception"
dest.mkdir(exist_ok=True)


def assess():
    found = []
    for d in (out / "followup", rep):
        for h, r in enumerate(read(d / "trajectories.gz")):
            for m, t in r["data"].items():
                if m.startswith("time") and t["direct"] > 50 and not t["loss"]:
                    found.append((d.name, h, m))
    assert found == [("followup", 7, "time5")]
    h = 7
    t = read(folder / "path-7.gz")
    assert t["cases"][5] == [5]
    items = {"entry": source(h)["hist"][-1]["terms"], "time5": models(h, t)["time5"]}
    seen = exclude()
    for i in range(12):
        reserve(rep / f"input-{i}.gz", seen)
    for f in [*rep.glob("duel-*.gz"), rep / "end.json.gz"]:
        for _, x, y in read(f):
            seen.add(key(x, y))
    t = cpu()
    roots = samples(False, 512, 127000000, seen)
    put(dest / "direct.gz", roots)
    put(dest / "end.json.gz", samples(True, 2048, 128000000, seen))
    put(dest / "games.gz", arena(h, items, roots))
    elapsed = cpu() - t
    cost = prove(h, items, dest)
    if not (dest / "cpu.json").exists():
        put(dest / "cpu.json", dict(collection_and_play=elapsed, proof=cost))


def report():
    g = read(dest / "games.gz")
    assert finish(g["names"], read(dest / "direct.gz"), g["rows"]) == g["scores"]
    points = [25 * v for v in g["scores"]["time5"]]
    avg = mean(points)
    assert len(points) == 512
    half = 1.964618 * stdev(points) / sqrt(512)
    p = read(dest / "proof-7.gz")
    assert p["names"] == ["entry", "time5"]
    for row, (a, z) in zip(read(dest / "end.json.gz"), p["rows"], strict=True):
        b, c = board(row)
        truth = dict(zip(a[::2], a[1::2]))
        assert truth == {m: move(b, c, m) for m in options(b, c)}
        assert all(-1 <= v <= truth[m] for m, v in zip(z[::2], z[1::2]))
    before, after = [
        {i for i, (_, z) in enumerate(p["rows"]) if z[j] == 1} for j in (1, 3)
    ]
    s = dict(
        direct=[avg, avg - half, avg + half],
        start=len(before),
        end=len(after),
        lost=sorted(before - after),
        added=sorted(after - before),
    )
    print(s, flush=True)
    put(dest / "summary.json", s)


if __name__ == "__main__":
    assess()
    report()
