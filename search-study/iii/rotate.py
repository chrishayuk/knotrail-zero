"""Post-fit symmetry, independent text interpreter and intervention witness."""

from pathlib import Path
import numpy as np
import json
from reversi_audit import save, root

data = np.loadtxt(Path("work/iii/othello.obs"), dtype=np.uint64)
game, turn, mine, theirs, action, top, *_ = data.T
starts = np.r_[0, np.flatnonzero((game[1:] != game[:-1]) | (turn[1:] != turn[:-1])) + 1]
counts = np.diff(np.r_[starts, len(action)])
at = np.repeat(np.arange(len(counts)), counts)
x = action.astype(int) % 8
y = action.astype(int) // 8


def predict(scores):
    return scores == np.maximum.reduceat(scores, starts)[at]


def evaluate(relation):
    rows = []
    for name, text in relation:
        vals = []
        for line in text.splitlines():
            _, w, _, *pred = line.split()
            hit = np.ones(len(x), bool)
            for term in pred:
                dy, dx, m = map(int, term.split(","))
                u, v = dx, dy
                if reflect:
                    u = -u
                for _ in range(rot):
                    u, v = -v, u
                f = (u, v)
                if f not in cache:
                    c, r = x + u, y + v
                    key = ((r * 8 + c) % 64).astype(np.uint64)
                    cache[f] = np.where(
                        (c < 0) | (c >= 8) | (r < 0) | (r >= 8),
                        8,
                        np.where(
                            (mine >> key) & 1, 2, np.where((theirs >> key) & 1, 4, 1)
                        ),
                    ).astype(np.uint8)
                hit &= (cache[f] & m) != 0
            vals.append(hit * float(w))
        scores = sum(vals, np.zeros(len(x)))
        rows.append((name, predict(scores), vals))
    return rows


def examples(fits):
    # Use the first replicated decision even when it is strategically mundane.
    y0 = fits[0][1] & fits[1][1] & fits[2][1]
    ok = np.logical_and.reduce(
        [np.add.reduceat(fit[1], starts) == 1 for fit in fits]
    ) & np.logical_or.reduceat(y0, starts)
    if not ok.any():
        return {"replicated_unique": 0}
    i = int(np.flatnonzero(ok)[0])
    s = starts[i]
    m, t = int(mine[s]), int(theirs[s])
    out = {
        "replicated_unique": int(sum(ok)),
        "game": int(game[s]),
        "ply": int(turn[s]),
        "mine": hex(m),
        "theirs": hex(t),
        "board": [
            "".join(
                "X" if m >> j & 1 else "O" if t >> j & 1 else "."
                for j in range(r * 8, r * 8 + 8)
            )
            for r in range(8)
        ],
    }
    area = slice(s, s + counts[i])
    cols = action[area]
    out["actions"] = cols.tolist()
    for name, dec, vals in fits:
        parts = [z[area] for z in vals]
        full = sum(parts, np.zeros(len(cols)))
        assert np.array_equal(full == full.max(), dec[area])
        changes = {}
        for j in range(len(parts)):
            alt = sum(parts[:j] + parts[j + 1 :], np.zeros(len(cols)))
            if not np.array_equal(alt == alt.max(), dec[area]):
                changes[j + 1] = cols[alt == alt.max()].tolist()
        out[name] = {
            "scores": full.tolist(),
            "chosen": int(cols[full.argmax()]),
            "after_deleting_term": changes,
        }
    return out


spec = []
for n in (64, 256, 1024):
    path = root if n == 64 else root / f"s{n}"
    for seed in range(421021, 421024):
        spec.append((f"{n}.{seed}", (path / f"{seed}.policy").read_text()))
rows = []
for reflect in (False, True):
    for rot in range(4):
        cache = {}
        fitted = evaluate(spec)
        if not reflect and not rot:
            witness = examples(fitted[-3:])
        for i, (name, proposed, _) in enumerate(fitted, 1):
            observed = ((top >> i) & 1) == 1
            same = np.logical_and.reduceat(observed == proposed, starts)
            strict = np.add.reduceat(observed, starts) < counts
            if not reflect and not rot:
                assert np.all(same)
            rows.append(
                [
                    name,
                    int(reflect),
                    rot,
                    len(starts),
                    sum(same),
                    sum(strict),
                    sum(strict & same),
                ]
            )
        del fitted
save(
    "rotation.csv",
    "model reflect quarter_turns decisions identical narrowed narrowed_identical",
    rows,
)
dest = root / "example.json"
text = json.dumps(witness, indent=2) + "\n"
if dest.exists():
    assert text == dest.read_text()
else:
    dest.write_text(text)

# Post-hoc spatial support of each learned predicate, ignoring reachability.
# No labels used in any player selection, fit or validation.
corners = {0, 7, 56, 63}
geometry = []
causal = []
for i, (name, text) in enumerate(spec, 1):
    single = set()
    for j, line in enumerate(text.splitlines()):
        _, w, _, *preds = line.split()
        feasible = set(range(64))
        for pred in preds:
            dy, dx, mask = map(int, pred.split(","))
            feasible = {
                cell
                for cell in feasible
                if mask
                & (7 if 0 <= cell % 8 + dx < 8 and 0 <= cell // 8 + dy < 8 else 8)
            }
        if len(feasible) == 1:
            single.add(j)
        geometry.append(
            [
                name,
                j + 1,
                w,
                len(feasible),
                " ".join(map(str, sorted(feasible))),
                int(bool(feasible) and feasible <= corners),
            ]
        )
    reflect = False
    rot = 0
    cache = {}
    _, top_full, terms = evaluate([(name, text)])[0]
    for category, remove in [("single", single), ("all", set(range(len(terms))))]:
        value = sum(
            (t for j, t in enumerate(terms) if j not in remove), np.zeros(len(x))
        )
        after = predict(value)
        eligible = np.isin(action, list(corners))
        opportunity = np.add.reduceat(eligible, starts)
        for c in [0, 7, 56, 63, -1]:
            belongs = eligible if c == -1 else action == c
            mask = (np.add.reduceat(belongs, starts) > 0) & (opportunity < counts)

            def fraction(chosen):
                return (
                    np.add.reduceat(chosen & belongs, starts)
                    / np.add.reduceat(chosen, starts)
                )[mask].mean()

            orig = fraction(top_full)
            alt = fraction(after)
            changed = np.logical_or.reduceat(top_full != after, starts)
            causal.append(
                [
                    name,
                    category,
                    len(remove),
                    int(sum(changed)),
                    c,
                    sum(mask),
                    sum(changed & mask),
                    *[round(v, 6) for v in (orig, alt, orig - alt)],
                ]
            )
save("geography.csv", "model term weight support indices only_corner", geometry)
save(
    "remove.csv",
    "model operands n_removed decisions_affected corner offered changed before after delta",
    causal,
)


# Compare acquisition of a preference with the actual geometry of terms.
# Compute margin contributions of matching terms and their causal necessity.
def choice_shift(scores, starts, at, is_target):
    opts = predict(scores)
    num = np.add.reduceat(opts & is_target, starts)
    den = np.add.reduceat(opts, starts)
    return num / den


effects = []
for name, text in spec[-3:]:
    _, winner, terms = evaluate([(name, text)])[0]
    full = sum(terms, np.zeros(len(x)))
    groups = np.add.reduceat(eligible, starts)
    active = (groups > 0) & (groups < counts)
    picks = choice_shift(full, starts, at, eligible)
    for j, term in enumerate(terms):
        alt = sum(terms[:j] + terms[j + 1 :], np.zeros(len(x)))
        changed = np.logical_or.reduceat(predict(alt) != winner, starts)
        d = picks - choice_shift(alt, starts, at, eligible)
        area = term != 0
        effects.append(
            [
                name,
                j + 1,
                sum(area),
                sum(eligible & area),
                sum(changed),
                sum(active & (d > 0)),
                sum(active & (d < 0)),
                round(float(d[active].mean()), 6),
            ]
        )
save(
    "term_effects.csv",
    "model term matches matches_corner changed higher lower delta",
    effects,
)
