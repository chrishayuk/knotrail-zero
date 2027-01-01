"""Paired estimates over openings and roots. No selection or training."""

from pathlib import Path
from statistics import mean, stdev
import json
import gzip

res = Path(__file__).resolve().parent / "results"


def read(name):
    return json.loads(gzip.decompress((res / name).read_bytes()))


def ci(vals):
    vals = list(vals)
    m = 100 * mean(vals)
    radius = 196 * stdev(vals) / len(vals) ** 0.5
    return f"{m:.2f} [{m - radius:.2f}, {m + radius:.2f}]"


def difference(x, y):
    return [a - b for a, b in zip(x, y, strict=True)]


def avg_delta(x, y):
    return ci(
        map(
            mean,
            zip(*(difference(a, b) for a, b in zip(x, y, strict=True)), strict=True),
        )
    )


def vectors(d, h):
    def get(pin):
        return [row[0] for row in d["proofs"][pin]]

    a, b = map(get, d["standalone"])
    v = {"A": a, "B": b}
    for end in ["fixed", "future"]:
        opt = d["plans"][f"{h}-{end}"]
        v[end + " last"] = get(opt["late"])
        pair = list(map(get, opt["pair"]))
        v[end + " middle"] = pair[1]
        v[end + " ceiling"] = [max(q) for q in zip(*pair)]
        for start in ["fixed", "future"]:
            flags = d["plans"][f"{h}-{start}"]["initial"]
            v[end if end == start else start + " then " + end] = [
                pair[z][i] for i, z in enumerate(flags)
            ]
    return v


def grid(panels):
    grid = {}
    for h in range(6):
        for d in panels:
            for k, x in vectors(d, h).items():
                grid.setdefault(k, [[] for _ in range(6)])[h].extend(x)
    return grid


def verdicts(panels):
    t = grid(panels)
    print(
        "| Programme | Wins, mean | Losses vs B | Gains vs B | Lost where both win | Gained where neither wins |"
    )
    print("|---|---:|---:|---:|---:|---:|")
    a, b = t["A"][0], t["B"][0]
    for name, x in t.items():
        vs = [(p, q, z) for hist in x for p, q, z in zip(a, b, hist)]
        counts = [
            sum(v) / 6
            for v in zip(
                *[
                    (z, q and not z, z and not q, p and q and not z, z and not (p or q))
                    for p, q, z in vs
                ]
            )
        ]
        print("|" + name + "|" + "|".join(f"{v:.2f}" for v in counts) + "|")
    print()
    for k, ref in [
        ("future", "fixed"),
        ("future", "B"),
        ("future", "fixed then future"),
        ("future then fixed", "fixed"),
    ]:
        print(
            "*",
            k,
            "minus",
            ref,
            "pp",
            avg_delta(t[k], t[ref]),
            "net wins per history",
            [sum(a) - sum(b) for a, b in zip(t[k], t[ref])],
        )
    print()
    if len(panels) == 2:
        print(
            "|History|Lessons|Step|Gained|Lost|Recovered within run|Wins|\n|---|---|---|---:|---:|---:|---:|"
        )
        for h in range(6):
            for mode in ["fixed", "future"]:
                previous = {i for i, z in enumerate(b) if z}
                seen = previous.copy()
                for stage in [mode + " last", mode + " middle", mode]:
                    now = {i for i, z in enumerate(t[stage][h]) if z}
                    print(
                        f"|{h}|{mode}|{stage}|{len(now - previous)}|{len(previous - now)}|{len((now - previous) & seen)}|{len(now)}|"
                    )
                    seen |= now
                    previous = now
        print()


def margin(y):
    return sum((y[i + 1] - y[i]) * (2 if i < 4 else 1) for i in range(0, 12, 2))


def lessons():
    rows = read("lessons.gz")
    print("## Effect of future switches on sampled teaching outcomes\n")
    print(
        "|Stage|Roots|Any change|Change in margin|Sign reversal|Same move, changed margin|\n|---|---:|---:|---:|---:|---:|"
    )
    for s in [2, 1, 0]:
        group = [r for h in range(6) for r in rows[f"{h}-{s}"]["rows"]]
        pairs = [(margin(r["fixed"]), margin(r["future"])) for r in group]
        print(
            f"|{s}|{len(group)}|{sum(r['fixed'] != r['future'] for r in group)}|{sum(a != b for a, b in pairs)}|{sum(a * b < 0 for a, b in pairs)}|{sum(a != b and r['offers'][0] == r['offers'][1] for (a, b), r in zip(pairs, group))}|"
        )
    print()


def matches():
    both = [read(f"matches{j}.gz") for j in range(2)]

    def pts(rows):
        return [mean((v + 1) / 2 for _, v, _ in r) for r in rows]

    print("## Direct • each admitted prefix\n")
    print(
        "|History|After offer|Score vs A|Change pp|Score vs B|Change pp|Overrides vs A|\n|---|---:|---:|---:|---:|---:|---:|"
    )
    for h in map(str, range(6)):
        last = None
        for k, ids in both[0]["stages"][h]:
            scores = [
                mean(pts([r for d in both for r in d["games"][key]])) for key in ids
            ]
            deltas = difference(scores, last or scores)
            edits = sum(
                c for d in both for pair in d["games"][ids[0]] for _, _, c in pair
            )
            print(
                f"|{h}|{k}|{scores[0]:.2%}|{100 * deltas[0]:+.2f}|{scores[1]:.2%}|{100 * deltas[1]:+.2f}|{edits}|"
            )
            last = scores
    print()
    for rival in (0, 1):
        for j, group in enumerate([[both[0]], [both[1]], both]):

            def collect(index):
                return [
                    pts(
                        [
                            r
                            for d in group
                            for r in d["games"][d["stages"][str(h)][index][1][rival]]
                        ]
                    )
                    for h in range(6)
                ]

            scores = collect(-1)
            print(
                "*",
                ["A", "B"][rival],
                ["first", "second", "combined"][j],
                "final %",
                ci(map(mean, zip(*scores))),
                "change from unmodified A, pp",
                avg_delta(scores, collect(0)),
            )
    print()


def mismatch(label="once", start=0):
    ds = [read(f"{label}{j}.gz") for j in range(2)]
    print("\n## Single intervention versus repeated deployment\n")
    print(f"Histories {start} to {start + 5}\n")
    for j, panels in enumerate([[ds[0]], [ds[1]], ds]):

        def by_arm(i):
            return [
                [
                    mean((1 + g[i][1]) / 2 for g in pair)
                    for d in panels
                    for pair in d["games"][str(h + start)]
                ]
                for h in range(6)
            ]

        once = by_arm(0)
        repeated = by_arm(1)
        print(
            "*",
            ["First", "Second", "Combined"][j],
            "once",
            ci(map(mean, zip(*once))),
            "repeated",
            ci(map(mean, zip(*repeated))),
            "paired pp",
            avg_delta(once, repeated),
        )
    print(
        "\n| Fit | Once | Repeated | Better once | Worse once | Repeated at least twice |\n|---|---:|---:|---:|---:|---:|"
    )
    for h in range(6):
        items = [g for d in ds for pair in d["games"][str(h + start)] for g in pair]
        print(
            f"|{h + start}|{mean(once[h]):.2%}|{mean(repeated[h]):.2%}|{sum(a[1] > b[1] for a, b in items)}|{sum(a[1] < b[1] for a, b in items)}|{sum(b[2] > 1 for a, b in items)}|"
        )


if __name__ == "__main__":
    print("# Consequence receipts\n")
    lessons()
    exams = [read(f"exam{j}.gz") for j in range(2)]
    for title, group in zip(
        ["First", "Second", "Combined"], [[exams[0]], [exams[1]], exams]
    ):
        print("##", title, "guarantee panel\n")
        verdicts(group)
    matches()
    mismatch()
    mismatch("validation", 6)
