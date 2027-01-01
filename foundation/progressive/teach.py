"""All legal actions, common random tapes. No exam access."""

from protocol import *


def clear():
    for f in [moves, base, obs, score, o.obs, o.moves, o.direct]:
        f.cache_clear()


def repeat_random(s, m, chain, seed):
    b = play(s, m)
    path = [m]
    rng = Random(seed)
    side = -1
    while ms := moves(b):
        a = ms[0] if len(ms) == 1 else pick(b, chain) if side == 1 else rng.choice(ms)
        path.append(a)
        b = play(b, a)
        side = -side
    return [bytes(path).hex(), side * margin(b)]


def fit(ss, lines, n, seed, mode="linear"):
    order = (
        list(range(n)) + list(range(512, 640))
        if n <= 512
        else list(range(512)) + list(range(640, n + 128)) + list(range(512, 640))
    )
    return trial([ss[i] for i in order], [lines[i] for i in order], n, mode, seed)


def band(h, j, ps):
    path = R / f"teach-{h}-{j}.gz"
    if path.exists() and "--check" not in sys.argv:
        return
    ss = [replay(p) for p in ps]
    seed = 961100000 + h * 100000 + j * 10000
    data = {}
    times = {}
    # Initial 640 are common. Only the cheaper A teacher can buy more fit rows.
    for name, chain in [("inherited", frozen(h)), ("A", encode([]))]:
        clear()
        start = time.process_time()
        lines, _ = investigate(ss[:640], chain, seed)
        label = time.process_time() - start
        fixed = fit(ss, lines, 512, seed)
        cpu = time.process_time() - start
        more = 0
        extra_cpu = 0
        if name == "A":
            cap = times["inherited"]["cpu"]
            saved = read(path)["A"]["extra"] if path.exists() else None
            step = label / 20
            while more < 512 and (
                more < saved if saved is not None else cpu + extra_cpu + step / 2 < cap
            ):
                x = 640 + more
                t = time.process_time()
                q, _ = investigate(ss[x : x + 32], chain, seed + x)
                lines.extend(q)
                more += 32
                extra_cpu += time.process_time() - t
                step = extra_cpu / (more // 32)
        times[name] = dict(cpu=cpu, label=label, extra=extra_cpu)
        t = time.process_time()
        priced = fit(ss, lines, 512 + more, seed) if more else fixed
        times[name]["refit"] = time.process_time() - t if more else 0
        # Independent noise diagnostic. The common fixed role is reused only in the mixed statistic.
        second = []
        t = time.process_time()
        for i in range(512, 640):
            if i % 32 == 0:
                guard()
            second.append(
                [repeat_random(ss[i], m, chain, seed + 5000 + i) for m in moves(ss[i])]
            )
        times[name]["diagnostic"] = time.process_time() - t
        trials = {"512": fixed, "priced": priced}
        if name == "inherited":
            for n in [64, 128, 256]:
                trials[str(n)] = fit(ss, lines, n, seed)
            for mode in ["product", "random"]:
                trials[mode] = fit(ss, lines, 512, seed, mode)
        data[name] = dict(lines=lines, second=second, extra=more, trials=trials)
    print(
        h,
        j,
        [(arm, round(r["cpu"], 2), round(r["extra"], 2)) for arm, r in times.items()],
        data["A"]["extra"],
        flush=True,
    )
    if not path.exists():
        save(
            R / f"clock-{h}-{j}.json",
            dict(arms=times, peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        )
    save(path, data)


if __name__ == "__main__":
    for h, run in enumerate(read(R / "training.gz")):
        for j, ps in enumerate(run["bands"]):
            band(h, j, ps)
