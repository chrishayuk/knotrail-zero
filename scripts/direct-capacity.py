"""Measure expressivity. Only self-play goes to linear feasibility tests."""

from pathlib import Path
import subprocess
import random
from collections import Counter
import numpy as np
from scipy.sparse import csr_matrix, hstack
from scipy.optimize import linprog

lab = Path("work/zero-iii")
root = Path("results/zero-iii")


def features(lines, model=None):
    rows = subprocess.check_output(
        ["target/release/examples/direct_features"] + ([str(model)] if model else []),
        text=True,
        input="\n".join(lines) + "\n",
    )
    for expected, row in zip(lines, rows.splitlines(), strict=True):
        s, *moves = row.split()
        assert s == expected
        yield {int(m[0]): sum(1 << int(i) for i in m.split(",")[1:]) for m in moves}


def constraints(v, target):
    # Earlier rival wins an exact tie, so the chosen move must strictly beat it.
    for c, t in v.items():
        if c != target:
            yield v[target] & ~t, t & ~v[target], c < target, c


def conflicts(label, rows):
    # A matching yields a lower bound on unavoidable misses. Each board is used at most once.
    entries = list(rows)
    out = []
    for full in (True, False):
        seen = {}
        taken = set()
        for s, y, v in entries:
            for a, b, strict, c in constraints(v, y):
                key = (v[y], v[c]) if full else (a, b)
                if key[0] == key[1] and strict:
                    other = None
                else:
                    other = next(
                        (
                            item
                            for item in seen.get(key[::-1], [])
                            if (item[2] or strict) and item[0] not in taken
                        ),
                        None,
                    )
                    if other is None:
                        continue
                taken.add(s)
                if other:
                    taken.add(other[0])
                out.append(
                    f"{label} {'exact' if full else 'linear'} {s} {y} {c} "
                    + (
                        " ".join(map(str, [other[0], other[1], other[3]]))
                        if other
                        else "-"
                    )
                )
                break
            if s not in taken:
                for a, b, strict, c in constraints(v, y):
                    key = (v[y], v[c]) if full else (a, b)
                    seen.setdefault(key, []).append((s, y, strict, c))
    print(label, len(entries), Counter(s.split()[1] for s in out), flush=True)
    return out


def feasible(entries, width=480):
    # Homogeneous, finite problem. Any strictly positive minimum margin can be rescaled to 1.
    indices = []
    values = []
    ptr = [0]
    rhs = []
    for _, y, v in entries:
        for a, b, strict, _ in constraints(v, y):
            for bits, sign in ((a, -1), (b, 1)):
                while bits:
                    mask = bits & -bits
                    indices.append(mask.bit_length() - 1)
                    values.append(sign)
                    bits -= mask
            ptr.append(len(indices))
            rhs.append(-int(strict))
    A = csr_matrix((values, indices, ptr), shape=(len(rhs), width))
    # Minimise the deficit of the strict comparisons. With free scale
    # the optimum is zero (feasible) or one (no positive joint margin).
    A1 = hstack([A, np.asarray(rhs)[:, None]], format="csr")
    for method in ("highs-ipm", "highs-ds"):
        result = linprog(
            np.r_[np.zeros(width), 1.0],
            A_ub=A1,
            b_ub=rhs,
            bounds=[(None, None)] * width + [(0, None)],
            method=method,
        )
        if not result.success:
            continue
        if result.fun < 1e-7 and np.max(A @ result.x[:width] - rhs) < 1e-6:
            return True
        # Verify a nonnegative combination of inequalities with zero feature sum
        # and a strictly positive required margin to numerical tolerance.
        y = -result.ineqlin.marginals
        if (
            result.fun > 0.999999
            and min(y) > -1e-8
            and np.max(np.abs(A.T @ y)) < 1e-7
            and -y @ rhs > 0.999999
        ):
            return False
    return None


def distinct(s):
    columns = [""] * 7
    for t, c in enumerate(s):
        columns[int(c)] += str(t % 2)
    return tuple(columns)


def main():
    output = []
    report = []
    for seed in range(301001, 301004):
        seen = set()
        target = {}
        for row in (lab / f"path-{seed}.txt").read_text().splitlines():
            idx, s, _, *data = row.split()
            k = distinct(s)
            if int(idx) >= 1024 or k in seen:
                continue
            seen.add(k)
            count = sum(len(c) < 6 for c in k)
            if count > 1:
                target[s] = int(data[count])
        entries = [
            (s, target[s], v) for s, v in zip(target, features(target), strict=True)
        ]
        output += conflicts(seed, entries)
        random.Random(seed).shuffle(entries)
        for n in (64, 128, 256, 512, 1024):
            status = [feasible(entries[j * n : (j + 1) * n]) for j in range(8)]
            print(seed, n, status.count(True), status.count(None), flush=True)
            report.append(
                f"{seed} {n} "
                + "".join(("?" if i is None else str(int(i))) for i in status)
            )
    # A diagnostic only. No fitting, no optimization, no policy output for external labels.
    seen = set()
    target = {}
    for row in (root / "referee.txt").read_text().splitlines():
        s, labels = row.split()
        best = "W" if "W" in labels else "D"
        if (
            len(set(labels) - {"X"}) < 2
            or labels.count(best) != 1
            or distinct(s) in seen
        ):
            continue
        target[s] = labels.index(best)
        seen.add(distinct(s))
    output += conflicts(
        "match",
        ((s, target[s], v) for s, v in zip(target, features(target), strict=True)),
    )
    (root / "conflicts.txt").write_text("\n".join(output) + "\n")
    (root / "capacity.txt").write_text("\n".join(report) + "\n")


if __name__ == "__main__":
    main()
