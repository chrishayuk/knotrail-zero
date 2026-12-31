"""Fresh extension outcomes and priced control. No player loaded."""

from report import *


def data(k):
    return [r for j in range(0, 256, 32) for r in load(out / f"t-{k}-{j}.gz")]


def compare(rows, k, a, b=None):
    def y(h, r, name):
        if name is None:
            return [0, 0]
        v = r["data"][h][name]
        return [v[1]] if k == "eight" else [t for _, t in v]

    z = []
    d = []
    allout = []
    for h in range(6):
        pairs = [(y(h, r, a), y(h, r, b)) for r in rows]
        d.append([(sum(x) - sum(t)) * (100 if k == "eight" else 25) for x, t in pairs])
        z.extend((xj, yj) for x, t in pairs for xj, yj in zip(x, t, strict=True))
        allout.extend(
            sum(x) * (100 if k == "eight" else 25) + (0 if k == "eight" else 50)
            for x, t in pairs
        )
    roots = list(map(mean, zip(*d)))
    fits = list(map(mean, d))
    return dict(
        score=mean(allout),
        roots=ci(roots),
        fits=ci(fits),
        byFit=fits,
        panels=[mean(roots[:128]), mean(roots[128:])],
        wdl=[sum(x == j for x, y in z) for j in [1, 0, -1]],
        gained=None if b is None else sum(x == 1 and y != 1 for x, y in z),
        lost=None if b is None else sum(x != 1 and y == 1 for x, y in z),
        kept=None if b is None else sum(x == y == 1 for x, y in z),
    )


def costs():
    times = [json.loads(s) for s in (out / "t-cpu.jsonl").read_text().splitlines()]
    assert len(set(tuple(row[:3]) for row in times)) == len(times) == 72
    cost = {}
    for h, i, a, cpu, fit in times:
        report = load(out / f"t{h}-l{i}.gz")[a]
        c = cost.setdefault(a, dict(roots=0, lines=0, plies=0, cpu=0, active=0))
        c["cpu"] += cpu + fit
        c["active"] += int(report["trial"]["admit"])
        c["roots"] += len(report["lines"])
        for states in report["lines"]:
            for trials in states:
                for p, y in trials:
                    c["lines"] += 1
                    c["plies"] += len(p) // 2
    for label, offset in [("original", 6), ("other", 0)]:
        for mode in ["withParent", "without"]:
            n = 0
            plies = 0
            for h in range(offset, offset + 6):
                for i in range(3):
                    both = load(
                        out.parent.parent / "novel/results" / f"tapes{h}-{i}.gz"
                    )
                    for state in both[mode] or both["withParent"]:
                        for trials in state:
                            for p, y in trials:
                                n += 1
                                plies += len(p) // 2
            cost[label + mode] = dict(lines=n, plies=plies, roots=6 * 3 * 1056)
    return cost


if __name__ == "__main__":
    result = dict(costs=costs())
    for kind in ["challenge", "eight"]:
        rows = data(kind)
        assert len(rows) == 256
        pairs = [
            ("inherit", "6"),
            ("equal", "6"),
            ("priced", "6"),
            ("inherit", "equal"),
            ("inherit", "priced"),
        ]
        if kind == "challenge":
            pairs.append(("head", None))
        result[kind] = {a + "-" + str(b): compare(rows, kind, a, b) for a, b in pairs}
        for name, r in result[kind].items():
            print(
                kind,
                name,
                round(r["score"], 3),
                r["roots"],
                r["fits"],
                r["gained"],
                r["lost"],
            )
    print(result["costs"])
    path = out / "t-summary.json"
    if path.exists():
        assert load(path) == result
    else:
        path.write_text(json.dumps(result, sort_keys=True) + "\n")
