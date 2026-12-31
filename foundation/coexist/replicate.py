"""Replication with cached policy scores and persistent branch identity."""

from exam import seen_training

from players import (
    old,
    out,
    parents,
    Random,
    sha256,
    load,
    write,
    advance,
    outcome,
    moves,
    choose,
    context,
    draw,
    key,
    replay,
    vote,
)

budgets = (1, 2, 4, 8, 16, 32)


def library():
    paths = {"A": parents[0], "B": parents[1]}
    for h in range(3):
        trial = load(old / f"o{h}-net.json")
        for step, t in enumerate(trial["steps"], 1):
            if t["accepted"] and (h, step) not in ((0, 3), (0, 9)):
                paths[f"h{h}.{step}"] = trial["models"][step]
    paths.update(value1=0, value0=1)
    return paths


def measure(b, p, policies):
    cache = {}

    def action(s, t, j):
        if (s, t) not in cache:
            ms = moves("o", s)
            if len(ms) == 1:
                cache[s, t] = [ms[0]] * len(policies)
            else:
                a = [choose("o", s, t, k) for k in range(2)]
                x = context("o", s, t, a)
                cache[s, t] = [
                    a[k if isinstance(k, int) else vote(k, x)] for k in policies
                ]
        return cache[s, t][j]

    def roll(j, seed):
        stream = Random(seed)
        s, t, side = b, p, 1
        while legal := moves("o", s):
            a = action(s, t, j) if side == 1 else stream.choice(legal)
            s = advance("o", s, a)
            t = t + (a,)
            side = -side
        return side * (s.count("B") - s.count("W"))

    rng = Random(sha256(("coexist/probe/" + b).encode()).digest())
    tape = [rng.getrandbits(64) for _ in range(max(budgets))]
    margins = [[roll(j, r) for r in tape] for j in range(len(policies))]
    proofs = []
    for j in range(len(policies)):
        choices = []

        def prove(s, t, side):
            legal = moves("o", s)
            if not legal:
                return outcome("o", s) == side
            if side == 1:
                a = action(s, t, j)
                choices.append(a)
                return prove(advance("o", s, a), t + (a,), -1)
            return all(prove(advance("o", s, a), t + (a,), 1) for a in legal)

        proofs.append([int(prove(b, p, 1)), bytes(choices).hex()])
    return dict(root=bytes(p).hex(), proofs=proofs, margins=margins)


if __name__ == "__main__":
    seen = seen_training()
    for name in ("first", "second"):
        for row in load(out / f"{name}.gz"):
            seen.add(key("o", replay("o", bytes.fromhex(row["root"]))))
    rng = Random(919202)
    data = []
    lib = library()
    for i in range(2048):
        p, b = draw(rng, seen)
        data.append(measure(b, p, list(lib.values())))
        if len(data) % 256 == 0:
            print("Replication", len(data), list(lib), flush=True)
    write(out / "replica.gz", dict(paths=list(lib), rows=data))
