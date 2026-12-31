"""Pair by opening before aggregating. Count solver grades separately from strategies."""

from archive import *
from check import signature, legal, win
from audit8 import data, get, prev
from collections import Counter
import tempfile, subprocess
from statistics import mean, stdev

names = ["composed", "bound", "anchored", "endings", "quiet"]


def actions(tag, grades):
    counts = {k: Counter() for k in names}
    ids = {k: set() for k in names}
    errors = set()
    ex = []
    for h in range(6):
        for i, ((a, mvs, hits), y) in enumerate(
            zip(read(tag + str(h)), grades, strict=True)
        ):
            top = max(v for v in y if v != None)
            if y[a] < top:
                errors.add(i)
            for j, k in enumerate(names):
                move = mvs[j]
                c = counts[k]
                assert y[move] != None
                c["optimal"] += y[move] == top
                if j < 4 and hits:
                    rows = hits[[0, 4, 1, 2][j]]
                    for r in rows:
                        neg = r[2] >= 0
                        assert y[r[2] if neg else r[3]] == (-1 if neg else 1), (
                            tag,
                            h,
                            i,
                            r,
                            y,
                        )
                    if rows and rows[0][2] < 0:
                        assert move == rows[0][3]
                        c["strategies"] += 1
                    if any(r[2] == a for r in rows):
                        c["refutations"] += 1
                if a == move:
                    continue
                c["changed"] += 1
                if y[move] > y[a]:
                    ids[k].add(i)
                    c["better"] += 1
                    c["to_win"] += y[move] == 1
                    if j == 0:
                        r = next(
                            r
                            for r in hits[0]
                            if (r[2] < 0 and r[3] == move) or r[2] == a
                        )
                        c["certified_new_win"] += r[2] < 0
                        c["new_combination"] += r[-1] == -1
                        c["only_composed"] += y[mvs[1]] <= y[a]
                        ex.append([i, h, a, move, r, y, mvs])
                elif y[move] == y[a]:
                    c["neutral"] += 1
                else:
                    c["worse"] += 1
    for k, c in counts.items():
        c["distinct_gains"] = len(ids[k])
        c["mean_gain"] = c["better"] / 6
        c["accuracy"] = c["optimal"] / 6 / len(grades)
    return dict(errors=len(errors), counts=counts, examples=ex)


def interval(mat):
    x = list(map(mean, zip(*mat, strict=True)))
    n = len(x)
    assert n in (160, 320)
    w = stdev(x) * (1.975 if n == 160 else 1.968) / n**0.5
    return [round(v, 5) for v in (mean(x), mean(x) - w, mean(x) + w)]


def games():
    starts = read("starts")
    logs = []
    assert len(set(signature(p[:6]) for p in starts)) == 320
    mats = {k: [] for k in names}
    out = {}
    for h in range(6):
        gs = read(f"games{h}")
        for k, rows in zip(names, gs, strict=True):
            vals = []
            c = out.setdefault(k, Counter())
            for p, pair in zip(starts, rows, strict=True):
                logs.append("R " + bytes(map(int, p)).hex())
                vals.append(50 + 25 * sum(x[1] for x in pair))
                for seat, (s, y, tr) in enumerate(pair):
                    logs.append(
                        "G " + bytes(map(int, s)).hex() + " " + str(y * (-1) ** seat)
                    )
                    c["WDL"[1 - y]] += 1
                    for j, (a, t) in zip(range(seat, len(s), 2), tr, strict=True):
                        c["turns"] += 1
                        c["different"] += a != int(s[j])
                        c["committed"] += bool(t)
            mats[k].append(vals)
    results = {}
    for k, mat in mats.items():
        results[k] = dict(
            totals=out[k],
            all=interval(mat),
            panels=[interval([v[j : j + 160] for v in mat]) for j in (0, 160)],
            build0=[mean(mat[0][j : j + 160]) for j in (0, 160)],
            fits=list(map(mean, mat)),
            paired_advantage_of_composed=interval(
                [[a - b for a, b in zip(u, v)] for u, v in zip(mats["composed"], mat)]
            ),
        )
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "grid"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", here.parent / "rc2/cscan.rs", "-o", exe],
            check=True,
        )
        results["verified"] = subprocess.check_output(
            [exe], input="\n".join(logs) + "\n", text=True
        ).strip()
    return results


def exclusions():
    panel = data()
    bad = {
        signature(p)
        for (p, a, y, _, d), rows in zip(panel, zip(*prev("routes")), strict=True)
        if y[a] != 1 == y[d]
        and all(y[x] != 1 == y[z] and y[m] != 1 for x, z, g, m in rows)
    }
    assert len(bad) == 23 and signature(panel[401][0]) in bad
    used = set(
        map(
            signature,
            old("roots") + old("starts") + old("rep") + [p for p, *_ in panel],
        )
    )
    for h in range(6):
        for p, *_ in old(f"proof{h}"):
            assert signature(p) not in bad
            used.add(signature(p))
    for key in ["roots", "starts"]:
        for p in read(key):
            assert signature(p) not in used
            used.add(signature(p))
    print("Excluded", len(bad))


if __name__ == "__main__":
    exclusions()
    for tag in sys.argv[1:] or ["games", "scope", "actions"]:
        if tag == "games":
            v = games()
            for k in names:
                print(k, v[k]["all"], v[k]["panels"])
        else:
            v = actions(
                tag, old("newgrades") if tag == "scope" else read("abstract_grades")
            )
            print(tag, v["errors"], v["counts"])
        record(tag + "Report", v)
