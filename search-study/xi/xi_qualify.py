"""Independent frozen-trajectory assessment and retrospective screen audit."""

from lattice import (
    read,
    put,
    sha,
    identity,
    source,
    cpu,
    key,
    out,
    offer,
    original_wins,
    interval,
)
from xi_learn import arms, folder, screening
from xi_fresh import prior, populate
from branches import arena
from examine import prove
from xi_frontier import measures


def assess():
    for f, v in read(folder / "lock.json").items():
        assert sha((folder / f).read_bytes()) == v
    seen = prior()
    for f in [out / "end.json.gz", *out.glob("direct-*.gz")]:
        for _, a, b in read(f):
            assert key(a, b) not in seen
            seen.add(key(a, b))
    populate(folder, 2000000, seen)
    for h in range(12):
        t = cpu()
        entry = source(h)["hist"][-1]["terms"]
        items = dict(entry=entry)
        steps = read(folder / f"learn-{h}.gz")
        for a in arms:
            last = entry
            for j, r in enumerate(steps):
                act = r["actions"][a]
                assert identity(last) == act["before"]
                last = act["terms"]
                items[a + str(j)] = last
        gate = read(folder / f"gate-{h}.gz")
        items["plain"] = gate["normal"]["trial"]["terms"]
        items["gated"] = gate["gate"]["trial"]["terms"]
        prove(h, items, folder)
        g = arena(h, items, read(folder / f"direct-{h}.gz"))
        put(folder / f"play-{h}.gz", g)
        audit = []
        for r in read(out / f"lattice-{h}.gz"):
            base, b, lesson, _ = offer(h, r["j"])
            mask, _ = screening(h, base, b, lesson)
            n, adds, drops, p = measures(r["wins"], r["pairs"])
            audit.append({a: [m, adds[m], drops[m], p[m]] for a, m in mask.items()})
        put(folder / f"screen-{h}.gz", audit)
        elapsed = cpu() - t
        print(h, round(elapsed, 3), flush=True)
        if not (folder / f"exam-{h}.json").exists():
            put(folder / f"exam-{h}.json", elapsed)


def report():
    output = []
    gates = []
    for h in range(12):
        p = read(folder / f"proof-{h}.gz")
        games = read(folder / f"play-{h}.gz")["scores"]
        start = original_wins(p, "entry")
        steps = read(folder / f"learn-{h}.gz")
        gate = read(folder / f"gate-{h}.gz")

        def score(name):
            return sum(games[name]) * 25 / 128

        def acc(name):
            idx = p["names"].index(name) * 2
            return sum(
                dict(zip(y[::2], y[1::2]))[z[idx]] == max(y[1::2]) for y, z in p["rows"]
            )

        gates.append(
            dict(
                h=h,
                changed=sum(gate["differ"]),
                parents=sum(t[3] >= 0 for t in gate["gate"]["trial"]["terms"][-8:]),
                delta=score("gated") - score("plain"),
                wins=original_wins(p, "gated").bit_count()
                - original_wins(p, "plain").bit_count(),
            )
        )
        history = dict(h=h, n=start.bit_count(), accuracy=acc("entry"))
        for a in arms:
            last = ever = start
            run = 0
            events = []
            for j, r in enumerate(steps):
                name = a + str(j)
                w = original_wins(p, name)
                act = r["actions"][a]
                if not act["take"]:
                    assert last == w
                inc = (w & ~last).bit_count()
                loss = (last & ~w).bit_count()
                run = run + 1 if inc > 0 and not loss else 0
                events.append(
                    dict(
                        take=act["take"],
                        added=inc,
                        new=(w & ~ever).bit_count(),
                        recovered=(w & ever & ~last).bit_count(),
                        lost=loss,
                        run=run,
                        missing=(start & ~w).bit_count(),
                        gain=(w & ~start).bit_count(),
                        net=w.bit_count() - start.bit_count(),
                        accuracy=acc(name),
                        strength=score(name),
                    )
                )
                ever |= w
                last = w
            history[a] = events
        output.append(history)
    put(folder / "trajectory.json", output)
    put(folder / "structure.json", gates)
    print(
        "gate",
        sum(x["parents"] for x in gates),
        sum(x["changed"] for x in gates),
        interval([x["delta"] for x in gates]),
    )
    for a in arms:
        allsteps = [e for r in output for e in r[a]]
        ends = [r[a][-1] for r in output]
        panel = [r[a] for h in range(12) for r in read(folder / f"screen-{h}.gz")]
        print(
            a,
            "screen",
            sum(g > 0 and l == 0 for m, g, l, t in panel),
            "takes",
            sum(e["take"] for e in allsteps),
            "lossless",
            sum(e["run"] > 0 for e in allsteps),
            "longest",
            max(e["run"] for e in allsteps),
            "joint final",
            sum(
                e["strength"] > 50 and not e["missing"] and e["gain"] > 0 for e in ends
            ),
            "lost gained",
            sum(e["missing"] for e in ends),
            sum(e["gain"] for e in ends),
            "score",
            interval([e["strength"] for e in ends]),
            "net",
            interval([e["net"] for e in ends]),
            "accuracy pp",
            interval(
                [
                    (e["accuracy"] - r["accuracy"]) * 100 / 1024
                    for e, r in zip(ends, output)
                ]
            ),
        )


if __name__ == "__main__":
    assess()
    report()
