"""A second set of extensions, purchased at the first cohort's measured price."""

from exam import *

assert disc
arms = ["inherit", "equal", "priced"]


def build():
    seen = prior()
    for j in range(6):
        for group in read(out / f"o{j}-roots.gz"):
            for p in group:
                seen.add(key(replay(p)))
    for exam in ("exam", "replication"):
        for paths in read(out / f"o-{exam}.json").values():
            for p in paths:
                seen.add(key(replay(p)))
    for h in range(6):
        rng = Random(953100 + h)
        sets = []
        for i in range(3, 7):
            sets.append(
                [
                    sample(
                        rng, 60 - rng.randint(levels[i - 1] + 1, levels[i]), seen, True
                    )
                    for _ in range(563)
                ]
            )
        save(out / f"t{h}-roots.gz", sets)
    return seen


def fit(h, tmp):
    history = read(o.out / f"history{h}.gz")
    prefix = []
    for j, roots in enumerate(read(o.out / f"roots{h}.gz")):
        t = history["stages"][j]["linear"]
        count = 1056 if t["reconsider"] else 960
        labels = read(o.out / f"tapes{h}-{j}.gz")["withParent"]
        register_stage(
            prefix,
            h + 6,
            "inherit",
            j,
            dict(
                spec=t["spec"],
                admit=t["accepted"],
                private=t["private"],
                recheck=t["reconsider"],
            ),
            roots[:count],
            768,
            digest(labels),
            True,
        )
    logs = {
        a: [dict(r, promote=a == "inherit" and r["promote"]) for r in prefix]
        for a in arms
    }
    view = {a: reopen(tmp / a, logs[a]) for a in arms}
    for i, paths in enumerate(read(out / f"t{h}-roots.gz"), 3):
        path = out / f"t{h}-l{i}.gz"
        stage = {}
        cached = read(path) if path.exists() and "--check" not in sys.argv else {}
        for a in arms:
            order = list(range(563 if a == "priced" else 352))
            chain = encode(active(view[a], "promote"))
            producer = digest([specs[k] for k in chain])
            seed = 95310000000 + h * 10000 + i * 1000
            if a in cached:
                entry = cached[a]
                assert entry["producer"] == producer
            else:
                ss = [replay(paths[j]) for j in order]
                for func in [base, score, obs, moves, o.direct, o.obs, o.moves]:
                    func.cache_clear()
                lines, cpu = investigate(ss, chain, seed)
                # Equal and priced share the first 256 fit and 96 private roots.
                # Append 154 fit and 57 private roots, preserving per-root streams.
                t = time.process_time()
                take = (
                    (
                        list(range(256))
                        + list(range(352, 506))
                        + list(range(256, 352))
                        + list(range(506, 563))
                    )
                    if a == "priced"
                    else order
                )
                trial_row = trial(
                    [ss[j] for j in take],
                    [lines[j] for j in take],
                    410 if a == "priced" else 256,
                    "linear",
                    seed,
                )
                fitcpu = time.process_time() - t
                entry = dict(producer=producer, trial=trial_row, lines=lines, take=take)
                with (
                    work / ("t-cold.jsonl" if "--check" in sys.argv else "t-cpu.jsonl")
                ).open("a") as stream:
                    print(json.dumps([h, i, a, cpu, fitcpu]), file=stream)
            stage[a] = entry
            register_stage(
                logs[a],
                h + 6,
                a,
                i,
                entry["trial"],
                [paths[j] for j in entry["take"]],
                410 if a == "priced" else 256,
                digest(entry["lines"]),
            )
            view[a] = reopen(tmp / f"{a}{i}", logs[a])
        assert stage["priced"]["lines"][:352] == stage["equal"]["lines"]
        save(path, stage)
        print(h, i, [stage[a]["trial"]["gain"] for a in arms], flush=True)
    save(out / f"t{h}-history.gz", dict(records=logs, views=view))
    return {a: active(view[a], "execute") for a in arms}


def evaluate(seen):
    players = read(out / "t-freeze.gz")
    rng = Random(953500)
    for kind in ["challenge", "eight"]:
        roots = [
            sample(rng, 52 if kind == "eight" else 8 + 8 * (i % 2), seen)
            for i in range(256)
        ]
        for i in range(0, len(roots), 32):
            guard()
            rows = []
            for p in roots[i : i + 32]:
                s = replay(p)
                data = []
                for ps in players:
                    prev = encode(ps["inherit"][:3])
                    assert all(encode(t[:3]) == prev for t in ps.values())
                    variants = {"6": prev, **{a: encode(t) for a, t in ps.items()}}
                    if kind == "eight":
                        row = {a: tree(s, c) for a, c in variants.items()}
                    else:
                        row = {
                            a: [
                                match(p, s, c, seat, lambda b, path: base(b))
                                for seat in range(2)
                            ]
                            for a, c in variants.items()
                        }
                        row["head"] = [
                            match(
                                p,
                                s,
                                variants["inherit"],
                                seat,
                                lambda b, path: pick(b, prev),
                            )
                            for seat in range(2)
                        ]
                    data.append(row)
                rows.append(dict(root=p, data=data))
            save(out / f"t-{kind}-{i}.gz", rows)
            print(kind, i, flush=True)


if __name__ == "__main__":
    seen = build()
    if "--test" in sys.argv:
        evaluate(seen)
    else:
        bank = []
        for h in range(6):
            with tempfile.TemporaryDirectory(dir=work) as d:
                bank.append(fit(h, Path(d)))
        save(out / "t-freeze.gz", bank)
