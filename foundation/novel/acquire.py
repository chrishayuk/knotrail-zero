"""No search tree verifier or endgame labels in this process."""

import sys, tempfile, itertools
from game import *
from model import proposal, choose
import numpy as np

sys.path.insert(0, "foundation/alpha")
from consumer import item, reopen, use


def investigate(s, chain, seed):
    # Common random numbers for the four opponent roles, separately per root.
    paths = []
    for a in moves(s):
        outcomes = []
        for role in range(4):
            state = play(s, a)
            seat = -1
            rng = Random(seed * 4 + role)
            trail = [a]
            while ms := moves(state):
                if len(ms) == 1:
                    m = ms[0]
                elif seat == 1:
                    m = choose(state, chain)
                elif role < 2:
                    m = direct(state, role)
                else:
                    m = rng.choice(ms)
                trail.append(m)
                state = play(state, m)
                seat = -seat
            outcomes.append([bytes(trail).hex(), seat * diff(state)])
        paths.append(outcomes)
    return paths


def centered(x, starts, n):
    return x - np.repeat(np.add.reduceat(x, starts, axis=0) / n[:, None], n, axis=0)


def fit(states, lines, mode, seed):
    n = np.array([len(moves(s)) for s in states])
    starts = np.r_[0, np.cumsum(n)[:-1]]
    x = np.array([row for s in states for row in obs(s)], dtype=float)
    # Normalisation without shifting preserves a literal product representation.
    comb = list(itertools.combinations_with_replacement(range(x.shape[1]), 2))
    z = np.column_stack((x, *[x[:, i] * x[:, j] for i, j in comb]))
    z = centered(z, starts, n)
    scale = np.maximum(1e-5, np.sqrt(np.mean(z * z, axis=0)))
    z /= scale
    rng = Random(seed)
    target = []
    for block in lines:
        y = [sum(sign(t) + t / 24 for p, t in trials) for trials in block]
        if mode == "sham":
            rng.shuffle(y)
        target += y
    y = centered(np.array(target)[:, None], starts, n).ravel()
    k = x.shape[1]
    order = list(range(k))
    for r in range(7):
        v = z[:, order]
        w = np.linalg.solve(v.T @ v + 25 * np.eye(len(order)), v.T @ y)
        if r == 6 or mode == "linear":
            break
        score = abs(z.T @ (y - v @ w))
        score[order] = -1
        if mode == "random":
            order.append(
                rng.choice([i for i in range(k, len(score)) if i not in order])
            )
        elif mode == "fixed":
            order.append(k + r)
        else:
            order.append(int(np.argmax(score)))
    terms = [(i, -1) for i in range(k)] + comb
    return [[*terms[i], round(float(b / scale[i]), 11)] for i, b in zip(order, w)]


def assess(states, data, spec):
    gain = changed = 0
    for s, lines in zip(states, data, strict=True):
        a = direct(s)
        b = proposal(s, spec)
        changed += a != b

        def value(m):
            return sum(sign(t) for _, t in lines[moves(s).index(m)])

        gain += value(b) - value(a)
    return [gain, changed]


def trial(states, data, mode, seed):
    spec = fit(states[:768], data[:768], mode, seed)
    private = assess(states[768:960], data[768:960], spec)
    reconsider = None
    if private[0] <= 0:
        reconsider = assess(states[960:], data[960:], spec)
    accepted = private[0] + (reconsider or [0])[0] > 0
    return dict(spec=spec, private=private, reconsider=reconsider, accepted=accepted)


def learn(h, folder):
    records = []
    receipt = []
    previous = []
    for j, paths in enumerate(read(out / f"roots{h}.gz")):
        states = [replay(bytes.fromhex(p)) for p in paths]
        seed = 928100000 + 10000 * h + 2000 * j
        lines = [investigate(s, previous, seed + i) for i, s in enumerate(states)]
        control = (
            [investigate(s, [], seed + i) for i, s in enumerate(states)] if j else lines
        )
        save(
            out / f"tapes{h}-{j}.gz",
            dict(withParent=lines, without=control if j else None),
        )
        row = {
            m: trial(states, lines, m, seed)
            for m in ("main", "linear", "random", "fixed", "sham")
        }
        row["scratch"] = trial(states, control, "main", seed)
        primary = row["main"]
        # Store actual graph grant IDs as parents for the teachers that executed.
        check_end = 1056 if primary["reconsider"] else 960
        rec = item(
            dict(fit=h, stage=j, trial=primary, labels=digest(lines), seed=seed),
            f"novel/h{h}/stage{j}",
            parents=[k for k, v in enumerate(previous) if not v],
            origins=[digest(p) for p in paths[:768]],
            checks=[digest(p) for p in paths[768:check_end]],
            execute=primary["accepted"],
            promote=primary["accepted"],
        )
        rec["promoted"] = [k for k, v in enumerate(previous) if v]
        rec["reason"] = (
            "laboratory transfer after paired positive net check"
            if primary["accepted"]
            else "retain without rights after independent reconsideration"
        )
        records.append(rec)
        view = reopen(folder / f"h{h}-{j}", records)
        previous = []
        for r in view["rows"]:
            if r["promote"]:
                spec = use(r, r["scope"], "promote")["trial"]["spec"]
                assert use(r, r["scope"])["trial"]["spec"] == spec
                previous.append(spec)
            else:
                previous.append(None)
        row["pin"] = view["pin"]
        receipt.append(row)
        print(
            h,
            j,
            [t["private"][0] for t in list(row.values())[:-1]],
            primary["accepted"],
            flush=True,
        )
    save(out / f"history{h}.gz", dict(stages=receipt, records=records, view=view))


if __name__ == "__main__":
    for h in map(int, [x for x in sys.argv[1:] if x != "--check"] or range(6)):
        with tempfile.TemporaryDirectory(dir=tmp) as d:
            learn(h, Path(d))
