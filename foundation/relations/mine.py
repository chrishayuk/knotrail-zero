from base import *
from collections import defaultdict
from itertools import product
from random import Random
from check import legal, win


def norm(v):
    return tuple(v.index(x) for x in v)


def mine(h):
    g = old(f"compiled{h}")
    S = g["strategy"]
    proofs = old(f"proof{h}")
    stock = defaultdict(list)

    def longer(b):
        return [(j, c) for j, c in enumerate(S[b][1]) if c >= 0 and S[c][1]]

    for k, (_, head, d, q) in enumerate(g["rules"]):
        a, ch = S[head]
        if not ch:
            continue
        v = ([d] if d >= 0 else []) + [a]
        p = proofs[k][0] + "".join(map(str, v))
        if any(win(p + j, True) for j in legal(p)):
            continue
        for j, b in longer(head):
            path = v + [S[b][0]]
            options = longer(b)
            if len(options) > 1:
                continue
            if options:
                t, c = options[0]
                if longer(c):
                    continue
                path.extend([t, S[c][0]])
            stock[(int(d >= 0), norm(path))].append((k, j, path))
    rng = Random(311 + h)
    records = []
    for deny in [0, 1]:
        for depth in [2, 4]:
            n = depth + deny
            for size in range(1, n + 1):
                universe = sorted(
                    set(
                        norm(list(t))
                        for t in product(range(size), repeat=n)
                        if len(set(t)) == size
                    )
                )
                support = lambda x: len({i for i, _, _ in stock.get((deny, x), [])})
                ranked = sorted(
                    (v for v in universe if support(v)), key=lambda v: (-support(v), v)
                )
                chosen = ranked[:2]
                control = rng.sample(universe, len(chosen))
                for v in universe:
                    obs = stock.get((deny, v), [])
                    # Reference sign, variables, evidence per reply, learned and random admission.
                    records.append(
                        [
                            deny,
                            list(v),
                            [list(x) for x in obs],
                            int(v in chosen),
                            int(v in control),
                        ]
                    )
    save(f"bank{h}", records)
    print(
        h,
        len(records),
        sum(bool(x[2]) for x in records),
        sum(x[3] for x in records),
        sum(len(x[2]) for x in records),
    )


if __name__ == "__main__":
    for h in range(6):
        mine(h)
