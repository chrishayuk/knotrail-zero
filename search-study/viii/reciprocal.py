"""Evaluate sealed crossovers. A pair compares complete decision vectors per history."""

from math import comb
from forks import read, put, dest, sha
from exchange import out
from examiner import prior_keys, arms, key, samples, prove, batch
from replay import board
from panel import options
from score import move
from measure import interval


def panels():
    lock = read(out / "lock.json")
    assert len(lock) == 12
    for f, digest in lock.items():
        assert sha((out / f).read_bytes()) == digest
    seen = prior_keys()
    for f in [dest / "actions.gz", dest / "end.json.gz", *dest.glob("o-*.gz")]:
        for _, a, b in read(f):
            seen.add(key(a, b))
    for h in range(12):
        for lesson in read(out / f"course-{h}.gz"):
            for _, a, b in lesson["traces"]:
                for r in a + b:
                    seen.add(key(r[1], r[2]))
    put(out / "actions.gz", samples(False, 512, 83000001, seen))
    put(out / "end.json.gz", samples(True, 256, 83000002, seen))


def assess(h):
    initial = arms(h)
    anchor = read(dest / f"fork-{h}.gz")["parents"][0]
    cut = initial["cut" + str(anchor)]
    items = {
        "on0": initial["on"],
        "fixed0": cut,
        "own0": cut,
        "reverse0": initial["on"],
    }
    for j, lesson in enumerate(read(out / f"course-{h}.gz"), 1):
        for m, v in lesson["fits"].items():
            items[m + str(j)] = v["after"]["terms"]
    rows = read(out / "actions.gz")
    lines, cost = batch(h, items, "scores", [(a, b) for _, a, b in rows])
    choices = {m: [] for m in items}
    for row, line in zip(rows, lines, strict=True):
        ms = options(*board(row))
        values = list(map(int, line.split()[1:]))
        assert len(values) == len(ms) * len(items)
        for i, m in enumerate(items):
            choices[m].append(
                ms[max(range(len(ms)), key=lambda j: values[j * len(items) + i])]
            )
    put(out / f"moves-{h}.gz", choices)
    return [cost, prove(h, items, out)]


def history(h, exact):
    proof = read(out / f"proof-{h}.gz")
    moves = read(out / f"moves-{h}.gz")
    for (a, z), truth in zip(proof["rows"], exact, strict=True):
        assert dict(zip(a[::2], a[1::2])) == truth and len(z) == 2 * len(moves)
        assert all(-1 <= v <= truth[m] for m, v in zip(z[::2], z[1::2]))
    wins = {
        m: {j for j, (_, z) in enumerate(proof["rows"]) if z[2 * i + 1] == 1}
        for i, m in enumerate(proof["names"])
    }
    courses = read(out / f"course-{h}.gz")
    names = ["on", "fixed", "own", "reverse"]
    traj = []
    for j in range(11):

        def dist(a, b):
            return (
                100
                * sum(
                    x != y
                    for x, y in zip(moves[a + str(j)], moves[b + str(j)], strict=True)
                )
                / 512
            )

        a = dist("on", "fixed")
        b = dist("own", "reverse")
        c = dist("on", "own")
        change = {}
        for m in names:
            w = wins[m + str(j)]
            before = wins[m + str(max(j - 1, 0))]
            ever = set().union(*(wins[m + str(i)] for i in range(j)))
            change[m] = dict(
                count=len(w),
                retained=len(w & wins[m + "0"]),
                lost=sorted(before - w),
                new=sorted(w - ever),
                recovered=sorted((w - before) & ever),
                accepted=bool(
                    j and courses[j - 1]["fits"][m]["after"]["selected"] != 99
                ),
            )
        traj.append(
            dict(
                on_stream=a,
                refit_stream=b,
                evolving=c,
                increment=c - (a + b) / 2,
                refit_feedback=dist("fixed", "own"),
                on_feedback=dist("on", "reverse"),
                skills=change,
            )
        )
    return traj


def report():
    exact = []
    for root in read(out / "end.json.gz"):
        b, c = board(root)
        exact.append({m: move(b, c, m) for m in options(b, c)})
    histories = [history(h, exact) for h in range(12)]
    put(out / "histories.gz", histories)
    summary = []
    for j in range(11):
        group = [t[j] for t in histories]
        row = {k: interval([x[k] for x in group]) for k in group[0] if k != "skills"}
        for k in ("on", "fixed", "own", "reverse"):
            tags = [x["skills"][k] for x in group]
            row[k] = {
                field: sum(
                    len(t[field]) if isinstance(t[field], list) else int(t[field])
                    for t in tags
                )
                for field in tags[0]
            }
        effects = [x["increment"] for x in group if x["increment"]]
        n = len(effects)
        pos = sum(v > 0 for v in effects)
        row["positive"] = pos
        row["ties"] = 12 - n
        row["sign_p"] = min(
            1, 2 * sum(comb(n, i) for i in range(min(pos, n - pos) + 1)) / 2**n
        )
        summary.append(row)
        print(
            j,
            *[row[k][0] for k in ("on_stream", "refit_stream", "evolving")],
            row["increment"],
            pos,
            flush=True,
        )
    put(out / "summary.json", summary)


if __name__ == "__main__":
    panels()
    costs = [assess(h) for h in range(12)]
    if not (out / "exam-cpu.json").exists():
        put(out / "exam-cpu.json", costs)
    report()
