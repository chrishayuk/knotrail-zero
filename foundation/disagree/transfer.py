"""Auxiliary tactical study, independent of the competitive route."""

from static_test import *


def draw():
    seen = origins() | {group(p) for p, a in panel()}
    rng = Random(779234)
    roots = []
    while len(roots) < 16384:
        p = "".join(str(rng.randrange(7)) for _ in range(6))
        if group(p) % 2:
            continue
        n = rng.randrange(8, 20)
        while True:
            flags = mask(p.encode())
            if flags < 0 or flags & 128 or group(p) in blocked:
                break
            options = [j for j in range(7) if flags >> j & 1]
            if len(p) == n:
                if len(options) > 1 and group(p) not in seen:
                    roots.append(p)
                    seen.add(group(p))
                break
            p += str(rng.choice(options))
    return roots


def run():
    roots = draw()
    pins = [read(L / f"fragment{i}.gz")["pin"] for i in range(6)]
    exps = [command("export", path(i, "fragment"), pin) for i, pin in enumerate(pins)]
    sets = [addresses(x["fragment"]) for x in exps]
    assert all(
        x["models"] == exps[0]["models"] and x["plan"] == exps[0]["plan"] for x in exps
    )
    matches = []
    moves = []
    with pipe([fragment, "base", path(0, "fragment"), pins[0]]) as base:
        f = Forest(exps[0]["models"]["old"])
        for i, p in enumerate(roots):
            if i % 512 == 0:
                check()
            a = choose(f.scores(p), int(base(p)[0]), exps[0]["plan"]["fallback"])
            moves.append(str(a))
            hits = active(p, universe)
            if hits:
                choices = []
                for keys in sets:
                    called = active(p, keys)
                    assert sorted(called) == sorted(
                        (m, k) for m, k in hits if k in keys
                    )
                    choices.append(proposals(a, called))
                matches.append([i, [[m, list(k)] for m, k in hits], choices])
    write(
        L / "transfer.gz",
        dict(roots=roots, moves="".join(moves), matches=matches, pins=pins),
    )
    print("frozen", len(matches), flush=True)


def solve():
    d = read(L / "transfer.gz")
    qs = ["".join(str(int(j) + 1) for j in d["roots"][i]) for i, _, _ in d["matches"]]
    book = os.getenv("DIRECT_BOOK", "../../work/crossover/7x6.book")
    answers = subprocess.check_output(
        ["work/rc2/pons", "-a", "-w", "-b", book],
        text=True,
        input="\n".join(qs) + "\n",
        timeout=270,
    )
    grade = {}
    for (i, _, _), q, line in zip(d["matches"], qs, answers.splitlines(), strict=True):
        key, *v = line.split()
        assert key == q and len(v) == 7
        grade[d["roots"][i]] = [None if x == "-1000" else sign(int(x)) for x in v]
    write(L / "transfer-grade.gz", grade)


if __name__ == "__main__":
    run()
    solve()
