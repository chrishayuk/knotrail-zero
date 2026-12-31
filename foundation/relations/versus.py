"""Post-hoc behavioural comparison against the same frozen predecessor.
Only a terminal draw/loss is a counterexample. An exhausted cap means unknown."""

from compete import *
from check import legal, win
import base as lab


def run():
    roots = lab.get("roots")
    claims = {}
    for h in range(6):
        for i, (a, v, rows) in enumerate(lab.get(f"actions{h}")):
            for r in rows:
                if r[0] < 0 and r[7] & 1:
                    assert r[1] == v[0]
                    claims.setdefault(i, []).append(h)
                    break
    results = {}
    with player(V / "museum", basepin()) as (f, _, _):
        for i in sorted(claims):
            p = roots[i]
            used = []

            def attempt(q):
                if len(used) >= 2000:
                    return "?"
                m = f(q, None)
                used.append(m)
                x = q + str(m)
                if win(x):
                    return ""
                if len(x) == 42:
                    return x
                for j in legal(x):
                    y = x + j
                    if win(y) or len(y) == 42:
                        return y
                for j in legal(x):
                    w = attempt(x + j)
                    if w:
                        return w
                return ""

            v = attempt(p)
            results[str(i)] = [claims[i], v, len(used)]
            if v and v != "?":
                print(i, claims[i], v, flush=True)
    lab.save("versus", results)
    print(
        len(results),
        sum(not v for _, v, _ in results.values()),
        sum(v == "?" for _, v, _ in results.values()),
    )


if __name__ == "__main__":
    run()
