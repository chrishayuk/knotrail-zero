"""Private revisions fitted exclusively from acquired rollout records."""

from record import save, table
from streams import unpack
from defaults import inputs, arms, choose, score
import numpy as np
import json


def subset(b, idx):
    return {key: x[idx] for key, x in b.items()}


def join(pool):
    return {key: np.concatenate([b[key] for b in pool]) for key in pool[0]}


def acquire(b, obs, idx):
    a = subset(b, idx)
    a["y"] = np.array(
        [[np.log1p(obs[i][m]) if m >= 0 else 0.0 for m in b["m"][i]] for i in idx]
    )
    return a


def invent(b, arm):
    legal = b["m"] >= 0
    if arm == "pair":
        legal &= b["rank"] < 2
    row, col = np.where(legal)
    counts = legal.sum(1)

    def center(a):
        starts = np.r_[0, counts.cumsum()[:-1]]
        return (
            a
            - (
                np.add.reduceat(a, starts, axis=0)
                / counts.reshape(-1, *([1] * (a.ndim - 1)))
            )[row]
        )

    x = center(b["x"][row, col])
    y = center(b["y"][row, col])
    head = np.linalg.solve(x.T @ x + 16 * np.eye(x.shape[1]), x.T @ y)
    residual = y - x @ head
    f = center(b["f"][row, col].astype(float))
    norm = 32 + (f * f).sum(0)
    ranked = np.argsort(-abs(residual @ f) / np.sqrt(norm), kind="stable")[:32]
    library = [(i, -1, False) for i in range(f.shape[1])]
    if arm != "atomic":
        # Products and exclusions of atoms associated with unexplained search evidence.
        extra = [
            (int(i), int(j), neg)
            for i in ranked
            for j in ranked
            if i != j
            for neg in ([True, False] if i < j else [True])
        ]
        raw = b["f"][row, col]
        # Select strongest candidates in bounded chunks to limit memory.
        ranked_extra = []
        for s in range(0, len(extra), 64):
            part = extra[s : s + 64]
            u, v, t = zip(*part, strict=True)
            a = center((raw[:, u] & (raw[:, v] ^ t)).astype(float))
            merit = abs(residual @ a) / np.sqrt(32 + (a * a).sum(0))
            ranked_extra.extend(zip(merit, part, strict=True))
        selected = [p for _, p in sorted(ranked_extra, reverse=True)[:160]]
        u, v, t = zip(*selected, strict=True)
        f = np.column_stack((f, center((raw[:, u] & (raw[:, v] ^ t)).astype(float))))
        library += selected
        norm = 32 + (f * f).sum(0)
    used = []
    terms = []
    for _ in range(24):
        grad = residual @ f
        strength = abs(grad) / np.sqrt(norm)
        strength[used] = -1
        j = int(strength.argmax())
        w = float(0.8 * grad[j] / norm[j])
        residual -= w * f[:, j]
        used.append(j)
        terms.append((*library[j], w))
    return dict(head=head.tolist(), pair=arm == "pair", extra=0.0, terms=terms)


def qualify(b, parent, candidate):
    prev = choose(b, parent)[0]
    y = b["y"]
    idx = np.arange(len(prev))
    baseline = y[idx, prev]
    best = 0
    selected = parent
    raw = score(b, candidate)
    for penalty in (1.5, 1.0, 0.6, 0.35, 0.15, 0.0):
        act = (raw + penalty * b["x"][:, :, 7]).argmax(1)
        net = (y[idx, act] - baseline).sum()
        if net > best:
            best = net
            selected = dict(candidate, extra=penalty)
    return selected, best


def main():
    rows = []
    for k in range(3):
        programs = {arm: [] for arm in arms}
        chosen = {arm: [] for arm in arms}
        train = {arm: [] for arm in arms}
        check = []
        for wave in range(5):
            boards, obs = unpack(f"batch-{k}-{wave}")
            b = inputs(k, boards)
            check.append(acquire(b, obs, np.arange(1536, 2048)))
            validation = join(check)
            for arm in arms:
                parent = programs[arm][-1] if wave else None
                _, gap = choose(subset(b, slice(1536)), parent)
                rng = np.random.default_rng(688000 + 10 * k + wave)
                hard = np.argsort(gap, kind="stable")[: 512 if arm != "random" else 0]
                other = np.setdiff1d(np.arange(1536), hard)
                idx = np.sort(
                    np.r_[hard, rng.choice(other, 768 - len(hard), replace=False)]
                ).astype(int)
                chosen[arm].append(idx.tolist())
                train[arm].append(acquire(b, obs, idx))
                new = invent(join(train[arm]), arm)
                retained, gain = qualify(validation, parent, new)
                programs[arm].append(retained)
                n = sum(t[1] >= 0 for t in retained["terms"]) if retained else 0
                rows.append(
                    [
                        k,
                        wave + 1,
                        arm,
                        len(idx),
                        len(validation["m"]),
                        int(gain > 0),
                        gain,
                        n,
                    ]
                )
            print(k, wave + 1, flush=True)
        for arm in arms:
            save(f"{arm}-{k}.json", json.dumps(programs[arm]) + "\n")
        save(f"admissions-{k}.json", json.dumps(chosen) + "\n")
    table(
        "practice.csv",
        "history cycle learner training cumulative_validation accepted gain compound_terms",
        rows,
    )


if __name__ == "__main__":
    main()
