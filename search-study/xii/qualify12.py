"""Fresh roots only after model freeze."""

from xii import out, read, put, inputs, pairs, exclude, generate, record, cpu, sha
import json
from fit12 import names
from lattice import key
from xi_fresh import prior


def sample(g):
    seen = exclude(g)
    for i in range(3):
        seen.update(map(tuple, read(out / f"{g}-train{i}.gz")["visited"]))
    if g == "o":
        earlier = prior()
        seen.update(earlier)
    for j, (kind, n) in enumerate(
        [("roots", 4096), ("games", 1024), ("challenge", 256)]
    ):
        f = out / f"{g}-{kind}.gz"
        if not f.exists():
            start = cpu()
            rows, _ = generate(g, kind, n, 150000000 + ord(g) * 100 + j, seen)
            put(f, rows)
            record(g + "-" + kind, cpu() - start)
        else:
            seen.update((r[0], r[1]) for r in read(f))
    if g == "o":
        for kind in ("roots", "games", "challenge"):
            for a, b, *_ in read(out / f"{g}-{kind}.gz"):
                assert key(a, b) not in earlier


def assess(g, h):
    path = out / f"{g}-{h}-exam.gz"
    if path.exists():
        return
    n = len(names) if h == 11 else 9
    f = out / f"{g}-models{n}.txt"
    data = {"names": names[:n]}
    t = cpu()
    for kind in ("games", "roots", "challenge") if h == 11 else ("games", "roots"):
        cmd = "play" if kind == "games" else "proof"
        roots = read(out / f"{g}-{kind}.gz")
        raw = inputs(g, h, cmd, f, body=pairs(roots))
        assert len(raw) == len(roots)
        results = [json.loads(v) for v in raw]
        for r, z in zip(roots, results, strict=True):
            if kind == "games":
                assert z[0] == 2 and len(z) == n and all(0 <= v <= 4 for v in z)
            else:
                assert len(z) == n + 1 and all(
                    v <= z[0] and (not win or v == 1) for m, v, win in z[1:]
                )
                if kind == "challenge":
                    assert z[1][0] == r[3] and z[2][0] == r[4]
        data[kind] = results
    put(path, data)
    record(g + str(h) + "-evaluation", cpu() - t)


def main():
    lock = read(out / "lock.json")
    assert lock["names"] == names
    for f, d in lock["sha"].items():
        assert sha((out / f).read_bytes()) == d
    for g in ("o", "c"):
        sample(g)
        assess(g, 11)
    for h in range(11):
        assess("o", h)


if __name__ == "__main__":
    main()
