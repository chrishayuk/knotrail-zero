"""Sensitivity on the solver diagnostics after removing exact overlap."""

from audit8 import *

panel = data()
trim = {signature(p) for i in range(6) for wave in get(f"tape{i}") for p, *_ in wave}
out = {}
for h in range(6):
    m = get(f"diagnostic{h}")["pair"]
    c = Counter()
    for (p, a, y, t, d), u in zip(panel, map(int, m), strict=True):
        if signature(p) in trim:
            continue
        b = max(v for v in y if v is not None)
        c["n"] += 1
        c["repairs"] += y[a] != b == y[u]
        c["losses"] += y[a] == b != y[u]
        c["available"] += y[a] != b == y[d]
        c["captured"] += y[a] != b == y[u] == y[d]
        c["errors"] += y[a] == b != y[d]
        c["both"] += y[a] == b != y[d] and y[u] != b
    out[h] = c
print({key: sum(x[key] for x in out.values()) for key in c})
