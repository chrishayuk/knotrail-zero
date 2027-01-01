"""A single exposed failure from QUIET. No fitting, selection or solver call."""

from evaluate import *
from further import path as queries

if __name__ == "__main__":
    p = getq("rep")[19071]
    y = dict(zip(queries(), getq("pathgrades"), strict=True))
    rows = []
    for h in range(6):
        with player_for(h) as (f, _):
            a, opts, hits, *_ = f(p)
            b, t = opts[0]
            recovery = f(p + "23")[1][0]
            actual = (continue_plan(t, 3) if t else recovery) if b == 2 else None
            rows.append([a, b, t, y[p][b], actual, recovery, y[p + "23"][recovery[0]]])
    print(rows)
    ar.record("bridge", json.loads(json.dumps(rows)))
