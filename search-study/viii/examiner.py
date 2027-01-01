"""Only for frozen, post-learning assessment."""

import sys
from forks import dest, prev, read, sha, put, lab
from selector import arms
from data import key
from examine import samples, prove, play, batch

sys.path.insert(0, str(prev.parents[1]))
from paired import excluded  # noqa: E402


def prior_keys():
    seen = excluded()
    files = list((prev.parents[1] / "results").glob("o-*.gz"))
    for stem in ("r", "w"):
        files += [prev / stem / "end.json.gz", *(prev / stem).glob("o-*.gz")]
    for f in files:
        for _, x, y in read(f):
            seen.add(key(x, y))
    for h in range(12):
        for lesson in read(dest / f"develop-{h}.gz"):
            for _, a, b in lesson["traces"]:
                for r in a + b:
                    seen.add(key(r[1], r[2]))
    return seen


def panels():
    seen = prior_keys()
    print("excluded", len(seen), flush=True)
    put(dest / "end.json.gz", samples(True, 256, 82010000, seen))
    put(dest / "actions.gz", samples(False, 256, 82020000, seen))
    for h in range(12):
        put(dest / f"o-{h}.gz", samples(False, 16, 82000000 + h, seen))


def assess(h):
    items = arms(h)
    rows = read(dest / "actions.gz")
    raw, sc = batch(h, items, "scores", [(x, y) for _, x, y in rows])
    moves = []
    for line in raw:
        values = list(map(int, line.split()[1:]))
        assert len(values) % len(items) == 0
        moves.append(
            [
                max(
                    range(len(values) // len(items)),
                    key=lambda i: values[i * len(items) + j],
                )
                for j in range(len(items))
            ]
        )
    put(dest / f"choices-{h}.gz", dict(names=list(items), rows=moves))
    proof = prove(h, items, dest)
    # Competitive comparisons cover anchors and each distinct parent cut.
    roster = [
        m
        for m in items
        if m in ("on", "flat", "temporary", "on4", "fixed4", "own4")
        or m.startswith("cut")
    ]
    game = play(h, items, dest, read(dest / f"o-{h}.gz"), roster, 82030000 + 32 * h)
    return dict(choices=sc, proof=proof, play=game)


if __name__ == "__main__":
    lock = read(dest / "lock.json")
    assert len(lock) == 25
    for name, d in lock.items():
        assert sha((dest / name).read_bytes()) == d
    panels()
    costs = []
    for h in range(12):
        f = lab / f"exam-{h}.json"
        if not f.exists():
            put(f, assess(h))
        costs.append(read(f))
        print("assessed", h, flush=True)
    if not (dest / "exam-cpu.json").exists():
        put(dest / "exam-cpu.json", costs)
