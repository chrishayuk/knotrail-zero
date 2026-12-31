from generate import run, out, write, load, digest
from permission_scores import games, paired, stats, final


def replicate(rows, vs=1):
    def credit(c):
        return paired(games(rows, [0, c], vs))

    a, b, r = map(credit, [0, 1, "repeat"])

    def compare(x, y):
        return stats([u - v for u, v in zip(x, y)])

    return dict(
        pairs=len(rows),
        baseline=stats(a),
        once=stats(b),
        repeat=stats(r),
        vs_once=compare(r, b),
        vs_base=compare(r, a),
    )


if __name__ == "__main__":
    for k in (4, 5):
        run(k)
    a, b = [load(out / f"panel{k}.gz") for k in (4, 5)]
    record = dict(
        fit=11,
        id=final[11],
        observations=digest(a + b),
        A=[replicate(x) for x in (a, b, a + b)],
        B=[replicate(x, 2) for x in (a[:128], b[:128], a[:128] + b[:128])],
    )
    write(out / "replication.json", record)
    print("fit 11", [p["repeat"] for p in record["A"]])
