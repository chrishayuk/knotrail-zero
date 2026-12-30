"""Isolated diagnostic only. No fitted coefficients leave this process."""

from common_acq import table
from observe import inputs, twin
from games import replay
from rounds import state
from scipy.optimize import linprog
from scipy import sparse
import numpy as np
import csv

cases = list(csv.DictReader((twin.out / "ot-exam.csv").open()))
boards = [
    state(*replay(8, [a if a != 64 else -1 for a in bytes.fromhex(d["path"])]))
    for d in cases
]
b = inputs(boards, 0)
r, m, f, x = (b[h] for h in ("r", "m", "f", "x"))
bad = []
targets = []
repairs = []
easy = []
ids = []
for i, row in enumerate(cases):
    d, g = [int(row[k]) for k in ("Direct", "Guided")]
    assert m[b["lead"][i]] == d
    v = list(map(int, row["exact"].split()))
    scores = dict(zip(v[::2], v[1::2]))
    win = max(scores.values())
    repair = scores[d] < win and scores[g] == win
    if repair:
        repairs.append(i)
        ids.append(
            [
                i,
                d,
                g,
                int(g in m[(r == i) & f[:, -2:-1].flatten()])
                or int(g in m[(r == i) & f[:, -3]]),
                scores[d],
                win,
            ]
        )
    if scores[d] == win:
        easy.append(i)
    targets.append(d if scores[d] == win else g)
    bad.extend([scores[j] < win for j in m[r == i]])
assert len(repairs) == 106 and len(easy) == 903
table("diagnosis-ids.csv", "board direct guided proposed value optimal", ids)
bad = np.array(bad)
winner = np.where(m == np.array(targets)[r])[0]
assert np.array_equal(r[winner], np.arange(len(cases)))
rows = []


def fit(tag, features, group, mask):
    a = features if sparse.issparse(features) else sparse.csr_matrix(features)
    mat = (a[winner[r[mask]]] - a[mask]).tocsr()
    # One shared margin slack per board, unit loss above a full reversal.
    counts = np.unique(r[mask], return_inverse=True)[1]
    n = counts.max() + 1
    slack = sparse.eye(n, format="csr")[counts]
    result = linprog(
        np.r_[np.zeros(mat.shape[1]), np.ones(n)],
        A_ub=-sparse.hstack([mat, slack]),
        b_ub=-np.ones(len(counts)),
        bounds=[(None, None)] * mat.shape[1] + [(0, None)] * n,
        method="highs",
        options={"threads": 1, "time_limit": 60},
    )
    if not result.success:
        print(tag, group, result.message, flush=True)
        return
    w = result.x[: mat.shape[1]]
    gap = mat @ w
    assert (gap + result.x[mat.shape[1] :][counts] >= 0.99999).all()
    failures = set(r[mask][gap < 0.99999])
    repairs_met = sum(i not in failures for i in repairs)
    protected = sum(i not in failures for i in easy) if group != "repair" else 0
    row = [
        tag,
        group,
        mat.shape[1],
        len(counts),
        round(result.fun, 6),
        repairs_met,
        protected,
    ]
    print(*row, flush=True)
    rows.append(row)


for tag, a in [
    ("scores", x),
    ("atoms", f.astype(float)),
    ("both", np.column_stack((x, f))),
]:
    fit(tag, a, "repair", np.isin(r, repairs) & (m != np.array(targets)[r]))
    fit(tag, a, "protect", np.isin(r, repairs + easy) & bad)
    fit(tag, a, "prescribe", np.isin(r, repairs + easy) & (m != np.array(targets)[r]))
# Sufficient in-sample test via a generic random subset of products.
u, v = np.triu_indices(f.shape[1], 1)
ix = np.random.default_rng(7420).permutation(len(u))[:4096]
prod = sparse.csr_matrix(f[:, u[ix]] & f[:, v[ix]], dtype=float)
a = sparse.hstack([sparse.csr_matrix(x), sparse.csr_matrix(f), prod], format="csr")
for group, mask in [("protect", bad), ("prescribe", m != np.array(targets)[r])]:
    mask = mask & np.isin(r, repairs + easy)
    mat = a[winner[r[mask]]] - a[mask]
    from scipy.sparse.linalg import lsqr

    w = lsqr(mat, np.ones(mat.shape[0]), atol=1e-9, btol=1e-9, iter_lim=4000)[0]
    if (mat @ w > 0.5).all():
        rows.append(["products", group, a.shape[1], int(mask.sum()), 0, 106, 903])
    else:
        fit("products", a, group, mask)
table(
    "feasible.csv",
    "representation test columns inequalities minimum_slack repaired retained",
    rows,
)
