from common4 import *


def wave(h, w, tag, seen):
    rng = Random(8110500 + 10 * h + w)
    rows = []
    with openfit(h, tag) as (act, _, _), pipe([J / "trace"]) as teacher:
        while len(rows) < 1024:
            p = "".join(str(rng.randrange(7)) for i in range(6))
            if group(p) % 2:
                continue
            start = 8 + rng.randrange(6)
            while len(p) <= 19 and len(rows) < 1024:
                options = mask(p.encode())
                if options < 0 or options & 128 or group(p) in blocked:
                    break
                ids = [i for i in range(7) if (options >> i) & 1]
                m = act(p, None)
                if len(p) >= start and len(ids) > 1 and group(p) not in seen:
                    if len(rows) % 128 == 0:
                        check()
                    seen.add(group(p))
                    *z, n = map(int, teacher("12 " + p))
                    assert ids == [a for a, x in enumerate(z) if x != -3000]
                    votes = sum(z[arg(f.scores(p))] < max(z) for f in committee)
                    rows.append([p, z, votes, n, m])
                    start = len(p) + 1 + rng.randrange(3)
                p += str(m if rng.random() < 0.72 else rng.choice(ids))
    return rows


def fit(h, k, examples, initial, n):
    db = path(h, initial)
    src = call("export", db, read(L / f"{initial}{h}.gz")["pin"])["models"]["old"]
    tmp = J / f"parent{h}"
    tmp.write_text(src)
    tape = "".join(
        p + " " + " ".join(map(str, z)) + " " + str(v) + "\n"
        for p, z, v, *_ in examples
    )
    t = cpu()
    run = subprocess.run(
        [J / "fit", "iter" if k == "first" else k, str(910 + h), str(n), tmp],
        text=True,
        input=tape,
        capture_output=True,
        check=True,
    )
    cost = cpu() - t
    assert len(run.stdout.splitlines()) == 189 + 32 - (16 if k == "first" else 0)
    proof = dict(
        tape=digest(examples),
        count=list(map(int, run.stderr.split())),
        parent=read(L / f"{initial}{h}.gz")["pin"],
        sources={
            str(p): hashfile(p)
            for p in [
                A / "fit.cpp",
                A / "acquire.py",
                A / "trace.cpp",
                A / "common4.py",
                B / "train.cpp",
                B / "teach.cpp",
                E / "build.py",
                E / "links.h",
                B / "direct.h",
            ]
        },
    )
    install(h, k, run.stdout, {group(p[:6]) for p, *_ in examples}, proof)
    return cost


def history(h):
    costs = {}
    install(h, "prefix", prefix(h), [], dict(inherited=188))
    seen = set()
    t = cpu()
    a = wave(h, 0, "prefix", seen)
    costs["first_teacher"] = cpu() - t
    costs["first"] = fit(h, "first", a, "prefix", 16)
    t = cpu()
    original = wave(h, 1, "prefix", seen.copy())
    costs["second_teacher"] = cpu() - t
    t = cpu()
    revised = wave(h, 1, "first", seen.copy())
    costs["revised_teacher"] = cpu() - t
    write(L / f"tape{h}.gz", [a, original, revised])
    for k in arms:
        costs[k] = fit(
            h,
            k,
            revised if k == "iter" else a + original,
            "first" if k == "iter" else "prefix",
            16 if k == "iter" else 32,
        )
    out = L / f"cpu{h}.json"
    if not out.exists():
        write(out, costs)
    print("frozen", h, costs, flush=True)


if __name__ == "__main__":
    committee = [Forest(prefix(h)) for h in range(6)]
    for h in range(6):
        if not path(h, "iter").exists() or not (L / f"iter{h}.gz").exists():
            history(h)
