"""Reconstruct every grant before freezing. No evaluation inputs."""

from train_bands import *
import json


def fit(h):
    data = read(out / f"{g}{h}-history.gz")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        for arm, items in data["records"].items():
            assert reopen(Path(tmp) / arm, items) == data["views"][arm]
    main, scratch = [
        active(data["views"][a], "execute") for a in ["inherit", "independent"]
    ]
    prefix = 3 if disc else 0
    assert active(data["views"]["inherit"], "promote") == main
    assert not any(active(data["views"]["independent"], "promote"))
    assert not disc or main[:3] == read(o.out / "refits.gz")[h]["linear"]
    variants = {"A": [], **{str(l): main[: i + 1] for i, l in enumerate(levels)}}
    controls = {a: main[:prefix].copy() for a in ["product", "random", "forced"]}
    costs = []
    for i, l in enumerate(levels):
        if i < prefix:
            continue
        stage = read(out / f"{g}{h}-l{i}.gz")
        for a in controls:
            t = stage["inherit"]["trial" if a == "forced" else a]
            controls[a].append(t["spec"] if a == "forced" or t["admit"] else None)
        for a, row in stage.items():
            lines = [p for root in row["lines"] for move in root for p, y in move]
            costs.append(
                dict(
                    h=h,
                    limit=l,
                    arm=a,
                    lines=len(lines),
                    plies=sum(len(p) // 2 for p in lines),
                    gain=row["trial"]["gain"],
                    changed=row["trial"]["changed"],
                )
            )
    for i, l in enumerate(levels):
        if l not in [16, levels[-1]]:
            continue
        for a, chain in dict(
            **controls, scratch=scratch, mixed=main[:prefix] + scratch[prefix:]
        ).items():
            variants[a + str(l)] = chain[: i + 1]
        # Execute only the last new rule over the common prefix.
        variants["withdraw" + str(l)] = (
            main[:prefix] + [None] * (i - prefix) + [main[i]]
        )
    return variants, costs


def freeze():
    players = []
    ledger = []
    for h in range(6):
        p, c = fit(h)
        players.append(p)
        ledger.extend(c)
    # One normalized game point per 100,000 simulated plies, charged for rejected proposals too.
    # Buy only complete prefix schedules so inherited dependencies cannot be obtained for free.
    scores = {}
    for a in ["inherit", "independent"]:
        for limit in levels:
            if disc and limit < 6:
                continue
            rows = [
                r
                for r in ledger
                if r["h"] < 3 and r["arm"] == a and r["limit"] <= limit
            ]
            scores[a + str(limit)] = sum(
                max(0, r["gain"]) / 2 - r["plies"] / 100000 for r in rows
            )
    best = max(scores, key=scores.get)
    print(g, scores, best)
    for p in players:
        n = int(best.removeprefix("independent").removeprefix("inherit"))
        j = levels.index(n) + 1
        p["investment"] = (
            p[str(n)]
            if best.startswith("inherit")
            else p["mixed" + str(levels[-1])][:j]
        )
    save(
        out / f"{g}-freeze.gz",
        dict(players=players, ledger=ledger, investment=scores, best=best),
    )
    for h, p in enumerate(players):
        for name in ["6", "16", str(levels[-1])]:
            write_native(work / f"{g}{h}-{name}.txt", p[name])
    print(g, digest(players), flush=True)


if __name__ == "__main__":
    freeze()
