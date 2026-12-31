"""Paired 2x2 feedback test including null paths, masks in 00,10,01,11 order."""

from generate import (
    prepare,
    mark,
    models,
    stage,
    load,
    write,
    digest,
    lab,
    out,
    fresh,
    ask,
    Random,
)
from permission_scores import stats, final
from seeds import new_programs
from statistics import mean
from pathlib import Path
import subprocess
import tempfile
import sys

binary = lab / "feedback/branches"


def arms(root):
    rows = []
    for record in ask([str(binary)], root).split(";"):
        path, z, i, j = record.split()
        rows.append([path, int(z), int(i), int(j)])
    assert len(rows) == 18 * 8
    return [
        root,
        [[rows[j : j + 4], rows[j + 4 : j + 8]] for j in range(0, len(rows), 8)],
    ]


def generate():
    seen = prepare()
    for group in load(out / "new-lessons.gz").values():
        for r in group:
            mark(seen, bytes.fromhex(r["id"]), True)
    for k in (7, 8):
        for path, _ in load(out / f"seed{k}.gz"):
            mark(seen, bytes.fromhex(path), True)
    entries, _ = models()
    programs = [entries[i] for i in final] + new_programs()[1:7]
    stage((programs, list(range(18))), binary, "feedback-pin.json", True)
    for k in (9, 10):
        rng = Random(7410300 + k)
        roots = [bytes(fresh(rng, seen, 8 + 8 * (i % 2))[0]).hex() for i in range(256)]
        rows = []
        for i in range(0, 256, 32):
            f = lab / f"feedback-{k}-{i}.gz"
            if not f.exists():
                write(f, [digest(programs), [arms(r) for r in roots[i : i + 32]]])
            pin, group = load(f)
            assert (
                digest(programs) == pin and [r[0] for r in group] == roots[i : i + 32]
            )
            rows.extend(group)
        write(out / f"feedback{k}.gz", rows)
        print(k, len(rows))


def report(rows, ids):
    paired = []
    by_fit = []
    opportunities = [0, 0]
    for root, group in rows:
        fits = []
        for i in ids:
            for seq in group[i]:
                for a in [0, 1]:
                    opportunities[a] += seq[a][3] >= 0
            y = [(z[1] + w[1] + 2) / 4 for z, w in zip(*group[i])]
            x = y[2] - y[0]
            v = y[3] - y[1]
            fits.append([*y, x, v, v - x])
        paired.append(list(map(mean, zip(*fits))))
        by_fit.append([f[-1] for f in fits])
    return dict(
        credits=list(map(stats, zip(*paired))),
        opportunities=opportunities,
        interaction_by_fit=[100 * mean(x) for x in zip(*by_fit)],
    )


def check(rows):
    def fork(a, b, j):
        assert a[j] == b[j]
        t = a[j]
        if t < 0:
            assert a == b
        else:
            assert (
                a[0][: 2 * t] == b[0][: 2 * t]
                and a[0][2 * t : 2 * t + 2] != b[0][2 * t : 2 * t + 2]
            )

    seen = {}
    assert len({r[0] for r in rows}) == 512
    for root, group in rows:
        for pair in group:
            for seat, (a, b, c, d) in enumerate(pair):
                assert a[:2] == group[0][seat][0][:2]
                fork(a, b, 2)
                fork(a, c, 3)
                fork(b, d, 3)
                for p, z, i, j in (a, b, c, d):
                    assert p.startswith(root)
                    assert i < 0 or i % 2 == seat
                    assert j < 0 or (j % 2 == seat and 0 <= i < j)
                    assert seen.setdefault(p, z * (-1) ** seat) == z * (-1) ** seat
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        assert list(
            map(
                int,
                subprocess.check_output(
                    [exe], text=True, input="".join("o " + s + "\n" for s in seen)
                ).split(),
            )
        ) == list(seen.values())
    return len(seen)


if __name__ == "__main__":
    if "--offline" not in sys.argv:
        generate()
    a, b = [load(out / f"feedback{k}.gz") for k in [9, 10]]
    results = dict(distinct=check(a + b), record=digest(a + b))
    for k, ids in [("original", range(12)), ("fresh", range(12, 18))]:
        results[k] = [report(p, ids) for p in (a, b, a + b)]
        print(k, results[k][-1])
    write(out / "feedback.json", results)
