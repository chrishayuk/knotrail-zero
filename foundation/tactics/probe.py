from policy import *
from static_test import panel, origins


def draw():
    seen = (
        origins()
        | {group(p) for p, a in panel()}
        | set(map(group, read(L / "transfer.gz")["roots"]))
    )
    roots = []
    rng = Random(8819943)
    while len(roots) < 8192:
        p = "".join(str(rng.randrange(7)) for i in range(6))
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


def measure():
    roots = draw()
    save3("roots", roots)
    for h in range(6):
        with loadgraph(h) as f:
            for label, pairs in [
                ("fresh", [(p, None) for p in roots]),
                ("past", panel()),
            ]:
                out = []
                for j, (p, old) in enumerate(pairs):
                    if j % 1024 == 0:
                        check()
                    a, _, _, hits = f.lookup(p)
                    if old is not None:
                        assert a == old
                    choices = [f.decide(p, k) for k in modes]
                    out.append(
                        [
                            a,
                            "".join(str(m) for m, t in choices),
                            [[i, s] for i, fl, s in hits],
                        ]
                    )
                save3(label + str(h), out)
                print(h, label, sum(bool(x[2]) for x in out), flush=True)


if __name__ == "__main__":
    measure()
