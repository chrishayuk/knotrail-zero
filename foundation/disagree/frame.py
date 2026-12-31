"""Only exposed six-ply parents. Generate new continuations on request."""

from common4 import *
from itertools import product


def frame():
    past = {}

    def register(lines):
        for p in lines:
            if len(p) == 6 and group(p) % 2:
                past.setdefault(group(p), p)

    register(
        [
            "".join(str(int(c) - 1) for c in s)
            for s in Path("results/championship/openings.txt")
            .read_text()
            .splitlines()[1:]
        ]
    )
    for tag in ["championship2", "clock-cup"]:
        register(Path(f"results/{tag}/openings.txt").read_text().splitlines())
    with gzip.open("foundation/native-clock/records.gz", "rt") as f:
        register(json.loads(next(f))["roots"].splitlines())
    for i in range(6):
        register(map(unpack, read(Z / f"c-train{i}.gz")["private"]))
    for i in range(2):
        register(map(unpack, read(Z / f"c-test{i}.gz")))
    omit = set(blocked)

    def add(roots, blob):
        if isinstance(blob, dict):
            for z in blob.values():
                add(roots, z)
        elif len(blob) == len(roots) and isinstance(blob[0][0][0], str):
            for p, pair in zip(roots, blob, strict=True):
                for s, _ in pair:
                    if len(s) >= 2:
                        omit.add(group(p + s[:2]))
        else:
            for z in blob:
                add(roots, z)

    old = read(R / "dev.gz")
    register(old)
    for item in R.glob("*.gz"):
        if item.stem.startswith(
            ("p", "fit-", "mix-", "deep-", "odds")
        ) and item.stem not in ("past", "proof"):
            add(old, read(item))
    for root, keys in [
        (R, ["hold", "native", "scale"]),
        (Z2, ["hold", "screen"]),
        (O, ["teacher", "hold", "external"]),
    ]:
        for k in keys:
            a = read(root / (k + ".gz"))
            register(a["roots"])
            if k == "scale":
                add(old, a["logs"][0])
                add(a["roots"], a["logs"][1:])
            else:
                add(a["roots"], a["games"])
            if "old" in a:
                add(a["roots"], a["old"])
    for i in range(6):
        add(old, read(Z2 / f"dev{i}.gz"))
        if i < 3:
            add(old, read(Z2 / f"duo{i}.gz"))
        for x in [
            *read(O / f"graphs{i}.gz").values(),
            read(O / f"high{i}.gz"),
            read(O / f"narrow{i}.gz"),
        ]:
            add(old, x["dev"])
        for wave in read(L / f"tape{i}.gz"):
            for p, *_ in wave:
                assert not group(p[:6]) % 2 and group(p) not in blocked
                omit.add(group(p[:8]))
    a = read(O / "teacher.gz")
    add(a["roots"], read(O / "long.gz"))
    assert len(past) == 3553, len(past)
    for p in a["roots"]:
        del past[group(p)]
    assert len(past) == 3297
    ordered = sorted(
        past, key=lambda k: hashlib.sha256(f"disagree1-{k}".encode()).digest()
    )
    return [past[k] for k in ordered], omit


def sample(tag):
    pool, omit = frame()
    for idx, (k, count, want) in enumerate(
        [("dev", 420, 192), ("hold", 420, 192), ("screen", 500, 256)]
    ):
        if k != tag:
            pool = pool[count:]
            omit.update(group(p) for p in read(L / f"{k}-roots.gz"))
            continue
        rng = Random(1908941 + idx)
        chosen = []
        for p in pool[:count]:
            suffix = list(product("0123456", repeat=2))
            rng.shuffle(suffix)
            for a, b in suffix:
                s = p + a + b
                if (
                    int(a) not in moves(replay(pack(p)))
                    or int(b) not in moves(replay(pack(p + a)))
                    or not moves(replay(pack(s)))
                ):
                    continue
                if group(s) in omit:
                    continue
                chosen.append(s)
                omit.add(group(s))
                break
            if len(chosen) == want:
                break
        assert len(chosen) == want
        write(L / f"{tag}-roots.gz", chosen)
        return chosen
    raise ValueError("confirmation locked")
