from runner import *
from static_test import panel, origins
from itertools import product


def fresh(nrows=8192, seed=9840121, additional=()):
    seen = (
        origins()
        | {group(p) for p, a in panel()}
        | set(map(group, read(L / "transfer.gz")["roots"]))
        | set(map(group, bank("roots")))
    )
    roots = []
    seen.update(map(group, additional))
    rng = Random(seed)
    while len(roots) < nrows:
        p = "".join(str(rng.randrange(7)) for _ in range(6))
        if group(p) % 2:
            continue
        n = rng.randrange(8, 20)
        while True:
            f = mask(p.encode())
            if f < 0 or f & 128 or group(p) in blocked:
                break
            valid = [j for j in range(7) if f >> j & 1]
            if len(p) == n:
                if len(valid) > 1 and group(p) not in seen:
                    roots.append(p)
                    seen.add(group(p))
                break
            p += str(rng.choice(valid))
    return roots


def openings(roots):
    dev, hold, match = (
        read(L / "dev-roots.gz"),
        read(L / "hold-roots.gz"),
        bank("match"),
    )
    seen = set(map(group, roots)) | blocked

    def exclude(ps, logs):
        for p, pair in zip(ps, logs, strict=True):
            for s, *_ in pair:
                if len(s) >= 2:
                    seen.add(group(p + s[:2]))

    for h in range(6):
        for k in arms + ["prefix"]:
            exclude(dev, read(L / f"dev-{k}{h}.gz"))
        for rows in read(L / "hold.gz")["games"][h].values():
            exclude(hold, rows)
        for v in bank(f"games{h}").values():
            exclude(match, v)
    exclude(hold, read(L / "hold.gz")["old"])
    pool = dev + hold + match
    r = Random(891726)
    r.shuffle(pool)
    result = []
    for p in pool:
        pairs = list(product("0123456", repeat=2))
        r.shuffle(pairs)
        for a, b in pairs:
            q = p + a + b
            if (
                int(a) not in moves(replay(pack(p)))
                or int(b) not in moves(replay(pack(p + a)))
                or not moves(replay(pack(q)))
                or group(q) in seen
            ):
                continue
            seen.add(group(q))
            result.append(q)
            break
        if len(result) == 320:
            break
    assert len(result) == 320
    return result


def game(g, f, p, seat, k):
    start = len(p)
    t = None
    s = replay(pack(p))
    log = []
    while moves(s):
        hits, a, z, flags = f(p)
        if len(p) % 2 == seat:
            m, t = (
                choose_step(g, hits, a, z, flags, k)
                if t is None
                else follow(g, t, int(p[-1]))
            )
            log.append([a, t])
        else:
            m = a
        assert m in moves(s)
        p += str(m)
        s = play(s, m)
    return [p[start:], margin(s) * (-1) ** (seat + len(p)), log]


def trial():
    roots = fresh()
    seeds = openings(roots)
    put("roots", roots)
    put("starts", seeds)
    for h in range(6):
        check()
        with reopen(h) as (prog, f):
            for tag, ps in [
                ("sample", roots),
                ("earlier", bank("roots")),
                ("diagnostic", [p for p, a in panel()]),
            ]:
                rows = []
                for p in ps:
                    hits, a, z, flags = f(p)
                    v = [choose_step(prog, hits, a, z, flags, k)[0] for k in modes3]
                    rows.append([a, v, hits])
                put(tag + str(h), rows)
                print(
                    h,
                    tag,
                    sum(bool(x[2]) for x in rows),
                    sum(a != v[0] for a, v, _ in rows),
                    flush=True,
                )
            logs = {
                k: [[game(prog, f, p, j, k) for j in range(2)] for p in seeds]
                for k in modes3
            }
            put(f"games{h}", logs)
            print(h, {k: mean(points(v)) for k, v in logs.items()}, flush=True)


if __name__ == "__main__":
    trial()
