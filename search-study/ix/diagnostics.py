"""Post hoc diagnostics. No branch or endpoint is selected or trained here."""

from statistics import mean
from curriculum import methods, out, read, put
from measure import interval


def diagnostic(h, trajectory):
    q = read(out / f"choices-{h}.gz")

    def gap(m, n, j):
        a, b = q["names"].index(m + str(j)), q["names"].index(n + str(j))
        return 100 * mean(r[a] != r[b] for r in q["rows"])

    proof = read(out / f"proof-{h}.gz")

    def wins(m):
        index = proof["names"].index(m)
        return {i for i, (_, z) in enumerate(proof["rows"]) if z[2 * index + 1] == 1}

    entry = wins("entry")
    ends = [wins(m + "10") for m in methods]
    covered = set.union(*ends)
    common = set.intersection(*ends)
    progress = {}
    for m, path in trajectory["trajectory"].items():
        delta = []
        last = len(entry)
        for item in path:
            d = item["wins"] - last
            if item["accepted"]:
                delta.append(d)
            else:
                assert not d
            last = item["wins"]
        progress[m] = [
            sum(v > 0 for v in delta),
            delta.count(0),
            sum(v < 0 for v in delta),
        ]
    return dict(
        gaps={m: [gap("self", m, j) for j in range(1, 11)] for m in methods},
        lost_all=sorted(entry - covered),
        retained_all=sorted(entry & common),
        added_all=sorted(common - entry),
        added_any=sorted(covered - entry),
        progress=progress,
    )


if __name__ == "__main__":
    rows = [diagnostic(h, r) for h, r in enumerate(read(out / "trajectories.gz"))]
    summary = {
        k: sum(len(r[k]) for r in rows)
        for k in ["lost_all", "retained_all", "added_all", "added_any"]
    }
    summary["gaps"] = {m: interval([r["gaps"][m][-1] for r in rows]) for m in methods}
    summary["progress"] = {
        m: [sum(r["progress"][m][j] for r in rows) for j in range(3)] for m in methods
    }
    print(summary)
    put(out / "diagnostics.json", dict(summary=summary, rows=rows))
