"""Exploratory capacity check on frozen templates only. Never export referee weights."""

import csv
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, eye, hstack
from structure_diagnose import lines, models
from structure_pairs import root, cap


def search(v, labels, width):
    # Choose one optimum on every board with consequential alternatives.
    # Reassign it to the highest scoring optimum after each soft-margin fit.
    # Test the final ranking in integer arithmetic, including the leftmost tie rule.
    starts = []
    ends = []
    x = []
    for s, lab in labels.items():
        best = next(c for c in "WDL" if c in lab)
        if len(set(lab) - {"X"}) == 1:
            continue
        starts.append([len(x) + i for i in v[s] if lab[i] == best])
        ends.append([len(x) + i for i in v[s] if lab[i] != best])
        x.extend([[(v[s].get(c, 0) >> j) & 1 for j in range(width)] for c in range(7)])
    features = csr_matrix(np.array(x, dtype=np.int64))
    rivals = np.concatenate(ends)
    n = len(rivals)
    objective = np.r_[np.zeros(width), np.ones(n)]
    rng = np.random.default_rng(123)
    best = len(labels)
    for trial in range(3):
        w = rng.integers(-10, 11, width) if trial else np.zeros(width, dtype=np.int64)
        visited = set()
        for step in range(12):
            sc = features @ w
            choices = tuple(max(g, key=lambda c: sc[c]) for g in starts)
            if choices in visited:
                break
            visited.add(choices)
            chosen = np.repeat(choices, [len(r) for r in ends])
            matrix = features[rivals] - features[chosen]
            sol = linprog(
                objective,
                A_ub=hstack((matrix, -eye(n)), format="csr"),
                b_ub=-np.ones(n),
                bounds=[(None, None)] * width + [(0, None)] * n,
                method="highs-ds",
            )
            assert sol.success and np.max(abs(sol.x[:width])) < 1e8
            w = np.rint(sol.x[:width] * 1000000).astype(np.int64)
            sc = features @ w
            missed = sum(
                max(g + r, key=lambda c: (sc[c], -c)) not in g
                for g, r in zip(starts, ends)
            )
            best = min(best, missed)
            if best == 0:
                return 0
    return best


def main():
    labels = dict(line.split() for line in lines("conflict-labels.txt"))
    cases = [r.split() for r in lines("theory.txt")]
    subset = {k: labels[k] for _, s, t, *_ in cases for k in [s, t]}
    with (root / "bounds.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("model boards achieved upper".split())
        for m in models():
            if m.stem.split("-")[0] not in ["direct", "ordinary", "structural"]:
                continue
            v = dict(zip(subset, cap["features"](subset, m), strict=True))
            width = len(m.read_text().splitlines()) - 1
            blocked = 0
            for s, t in [
                ("602210222111100021033333", "1211261221223333331"),
                ("65021522255433333", "536641333350225522"),
                ("642013444222", "264310444222"),
            ]:
                a, b = [
                    [
                        i
                        for i, c in enumerate(labels[k])
                        if c == next(y for y in "WDL" if y in labels[k])
                    ]
                    for k in (s, t)
                ]
                assert set(a).isdisjoint(b)
                blocked += all(v[s][c] == v[t][c] for c in a + b)
            failed = search(v, subset, width)
            print(m.stem, failed, blocked, flush=True)
            assert failed >= blocked
            out.writerow(
                [m.stem, len(subset), len(subset) - failed, len(subset) - blocked]
            )


if __name__ == "__main__":
    main()
