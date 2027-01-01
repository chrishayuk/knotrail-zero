"""Only sampled play labels enter this process. Checkpoint after each horizon."""

from lab import *
import os, resource, time, tempfile, json


def guard():
    if (work / "STOP").exists():
        raise RuntimeError("stopped by request; rerun to resume")
    if os.getloadavg()[0] > max(6, os.cpu_count() * 0.85):
        time.sleep(2)


def roots():
    seen = prior()
    for h in range(6):
        path = out / f"{g}{h}-roots.gz"
        rng = Random((950100 if disc else 951100) + h)
        if path.exists():
            data = read(path)
            for group in data:
                for p in group:
                    k = key(replay(p))
                    assert k not in seen
                    seen.add(k)
        else:
            data = []
            for i, limit in enumerate(levels):
                if disc and i < 3:
                    data.append([])
                    continue
                n = 352 if limit <= 16 else 144
                total = 60 if disc else 42
                lower = levels[i - 1] + 1 if i else 2
                # A single empty square cannot have two different placements.
                data.append(
                    [
                        sample(
                            rng,
                            total - rng.randint(lower, min(limit, total - 8)),
                            seen,
                            True,
                        )
                        for _ in range(n)
                    ]
                )
            save(path, data)
        print(g, h, "roots", len(seen), flush=True)


def line(s, m, chain, seed):
    paths = []
    for fixed in (True, False):
        b = play(s, m)
        trace = [m]
        signum = -1
        tape = Random(seed)
        while ms := moves(b):
            if len(ms) == 1:
                a = ms[0]
            elif signum == 1:
                a = pick(b, chain)
            elif fixed:
                a = base(b)
            else:
                a = tape.choice(ms)
            trace.append(a)
            b = play(b, a)
            signum = -signum
        paths.append([bytes(trace).hex(), signum * margin(b)])
    return paths


def investigate(states, chain, seed):
    # Equal action and role counts, no branch early stopping except at terminal states.
    start = time.process_time()
    result = []
    for i, s in enumerate(states):
        if not i % 48:
            guard()
        result.append([line(s, m, chain, seed + i) for m in moves(s)])
    return result, time.process_time() - start


def trial(states, lines, n, mode, seed):
    rule = acquire.fit(states[:n], lines[:n], mode, seed)
    idx = register(rule)
    val = []
    for s, group in zip(states[n:], lines[n:], strict=True):
        a = base(s)
        b = score(s, idx)

        def value(m):
            return sum(sign(t) for _, t in group[moves(s).index(m)])

        val.append([value(b) - value(a), int(a != b)])
    gain = sum(t[0] for t in val)
    return dict(spec=rule, gain=gain, changed=sum(t[1] for t in val), admit=gain > 0)


def register_stage(records, h, arm, i, trial, paths, n, labels, old=False):
    allow = trial["admit"]
    info = dict(rule=trial, limit=levels[i], labels=labels)
    record = item(
        info,
        f"depth/{g}/{h}/{arm}/{levels[i]}",
        origins=[digest(p) for p in paths[:n]],
        checks=[digest(p) for p in paths[n:]],
        execute=allow,
        promote=allow and arm == "inherit",
        complete=False,
    )
    if arm == "inherit" and not old:
        record["promoted"] = [j for j, t in enumerate(records) if t["promote"]]
        record["parents"] = [j for j, t in enumerate(records) if not t["promote"]]
    record["reason"] = (
        "archived prefix, earlier producer provenance external"
        if old
        else (
            "private paired net positive"
            if allow
            else "withheld for nonpositive paired outcomes"
        )
    )
    records.append(record)


def active(view, permission):
    return [
        use(t, t["scope"], permission)["rule"]["spec"] if t[permission] else None
        for t in view["rows"]
    ]


def run(h, d):
    arms = ["inherit", "independent"]
    logs = {a: [] for a in arms}
    data = read(out / f"{g}{h}-roots.gz")
    stages = []
    if disc:
        old = read(o.out / f"history{h+6}.gz")
        for j, paths in enumerate(read(o.out / f"roots{h+6}.gz")):
            labels = read(o.out / f"tapes{h+6}-{j}.gz")
            stages.append({})
            for a in arms:
                y = (
                    labels["withParent"]
                    if a == "inherit" or not j
                    else labels["without"]
                )
                if a == "inherit":
                    t = old["stages"][j]["linear"]
                else:
                    t = acquire.trial([replay(p) for p in paths], y, "linear", 0)
                count = 1056 if t["reconsider"] else 960
                spec = dict(
                    spec=t["spec"],
                    admit=t["accepted"],
                    private=t["private"],
                    recheck=t["reconsider"],
                )
                register_stage(
                    logs[a], h, a, j, spec, paths[:count], 768, digest(y), True
                )
        view = {a: reopen(d / a, logs[a]) for a in arms}
        assert (
            active(view["inherit"], "execute") == read(o.out / "refits.gz")[h]["linear"]
        )
    for i, paths in enumerate(data):
        if not paths:
            continue
        states = [replay(p) for p in paths]
        n = 256 if levels[i] <= 16 else 96
        seed = (950100 if disc else 951100) * 100000 + h * 10000 + i * 1000
        f = out / f"{g}{h}-l{i}.gz"
        cached = read(f) if f.exists() and "--check" not in sys.argv else {}
        stage = {}
        for a in arms:
            chain = encode(active(view[a], "promote") if i else [])
            if cached:
                result = cached[a]
                assert result["producer"] == digest([specs[k] for k in chain])
            else:
                base.cache_clear()
                score.cache_clear()
                obs.cache_clear()
                moves.cache_clear()
                lines, cpu = investigate(states, chain, seed)
                start = time.process_time()
                t = trial(states, lines, n, "linear", seed)
                elapsed = time.process_time() - start
                result = dict(
                    producer=digest([specs[k] for k in chain]), trial=t, lines=lines
                )
                if a == "inherit":
                    for m in ["product", "random"]:
                        result[m] = trial(states, lines, n, m, seed)
                with (work / f"{g}-cpu.jsonl").open("a") as stream:
                    print(
                        json.dumps(
                            [
                                h,
                                i,
                                a,
                                cpu,
                                elapsed,
                                resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                            ]
                        ),
                        file=stream,
                    )
            stage[a] = result
            register_stage(
                logs[a], h, a, i, result["trial"], paths, n, digest(result["lines"])
            )
        save(f, stage)
        view = {a: reopen(d / f"{a}{i}", logs[a]) for a in arms}
        stages.append({a: view[a]["pin"] for a in arms})
        print(g, h, levels[i], *[stage[a]["trial"]["gain"] for a in arms], flush=True)
    save(out / f"{g}{h}-history.gz", dict(records=logs, views=view, pins=stages))


if __name__ == "__main__":
    if "--fit" not in sys.argv:
        roots()
    if "--roots" not in sys.argv:
        for h in range(6):
            with tempfile.TemporaryDirectory(dir=work) as d:
                run(h, Path(d))
