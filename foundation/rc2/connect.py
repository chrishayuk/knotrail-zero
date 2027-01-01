from common import *

assert not disc


def generate():
    import runpy, gzip

    seen = prior()
    for h in range(6):
        for ps in read(out / f"c{h}-roots.gz"):
            for p in ps:
                seen.add(key(replay(p)))
    for name in ("exam", "replication"):
        for ps in read(out / f"c-{name}.json").values():
            for p in ps:
                seen.add(key(replay(p)))
    old = Path("results/championship2/openings.txt").read_text().splitlines()
    with gzip.open("foundation/native-clock/records.gz", "rt") as f:
        oldroots = json.loads(next(f))["roots"]
    for p in (
        old
        + oldroots.splitlines()
        + Path("results/clock-cup/openings.txt").read_text().splitlines()
    ):
        if isinstance(p, str) and len(p) == 6 and p.isdigit():
            seen.add(key(replay(bytes(map(int, p)).hex())))
    for h in range(6):
        rng = Random(972100 + h)
        ps = [roots(16384, rng, lo, lo + 5, seen, True) for lo in (8, 14, 20)]
        priv = roots(64, Random(972200 + h), 6, 6, seen)
        save(Z / f"c-train{h}.gz", dict(bands=ps, private=priv))
        print("sampled", h, flush=True)
        yield h
    for j in range(2):
        save(Z / f"c-test{j}.gz", roots(256, Random(972500 + j), 6, 6, seen))
    rng = Random(972505)
    cases = [
        roots(96, rng, a, b, seen)
        for a, b in [(3, 7), (8, 13), (14, 19), (20, 25), (26, 31), (32, 41)]
    ]
    cases[0] = [""] + roots(2, rng, 1, 2, seen) + cases[0]
    save(Z / "c-solve.gz", cases)


def fixed(h):
    for j, paths in enumerate(read(Z / f"c-train{h}.gz")["bands"]):
        path = Z / f"c-lines{h}-{j}.gz"
        if path.exists():
            continue
        t = time.process_time()
        lines = []
        for i, p in enumerate(paths):
            if i % 256 == 0:
                guard()
            lines.append(label(replay(p), base))
        save(path, lines)
        print("label", h, j, time.process_time() - t, flush=True)


if __name__ == "__main__":
    for h in generate():
        fixed(h)
