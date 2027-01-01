from frame import *


def play8(roots, act, foe):
    return [[[s[2:], v] for s, v in pair] for pair in games(roots, act, foe)]


def nominate():
    roots = sample("dev")
    scores = {}
    for k in arms + ["prefix"]:
        rows = []
        for h in range(6):
            check()
            loc = L / f"dev-{k}{h}.gz"
            if not loc.exists():
                with openfit(h, k) as (act, ref, _):
                    write(loc, play8(roots, act, ref))
            rows.append(mean(points(read(loc))))
        print(k, mean(rows), flush=True)
        scores[k] = rows
    k = max(arms, key=lambda a: mean(scores[a]))
    write(
        L / "frozen.json",
        dict(
            dev=scores,
            nominee=k,
            pins=[read(L / f"{k}{h}.gz")["pin"] for h in range(6)],
        ),
    )
    return k


def assess(k, stage):
    inputs = sample(stage)
    with ExitStack() as stack:
        old, f1, _ = stack.enter_context(player(V / "museum", (V / "pin").read_text()))
        if stage == "screen":
            from examine import rival

            net = stack.enter_context(rival())
            foe = lambda p, s: max(moves(s), key=net(p).__getitem__)
        else:
            foe = f1
        ref = play8(inputs, old, foe)
        logs = []
        for h in range(6):
            with openfit(h, k) as (act, _, d):
                a = dict(new=play8(inputs, act, foe))
                if stage == "hold":
                    a["versus"] = play8(inputs, act, old)
                logs.append(a)
        write(L / f"{stage}.gz", dict(arm=k, games=logs, old=ref))
        stats = {name: [mean(points(row[name])) for row in logs] for name in a}
        print(stage, stats, mean(points(ref)), flush=True)
        return all(min(x[0], mean(x)) > 50 for x in stats.values()) and (
            stage == "hold" or mean(stats["new"]) > mean(points(ref))
        )


if __name__ == "__main__":
    k = nominate()
    if assess(k, "hold"):
        print("admitted", assess(k, "screen"))
