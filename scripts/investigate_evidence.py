"""Post-freeze evaluation. Only this side sees solved outcomes."""

import csv
from collections import defaultdict
import numpy as np
from scipy.special import expit
from scipy.stats import rankdata
import investigate as study
from investigate import lab, root, Bank, static, relations, bounds, unresolved
from investigate_freeze import pilot, reversal
from investigate_order import audit
from structure_diagnose import seen, key, lines

tables = defaultdict(list)


def auc(y, risk):
    k = int(y.sum())
    return (
        round((rankdata(risk)[y].sum() - k * (k + 1) / 2) / (k * (len(y) - k)), 5)
        if 0 < k < len(y)
        else ""
    )


def coverage(group, name, r, truth, legal):
    # Each pair of legal actions appears once regardless of direction.
    useful = (
        legal[:, :, None] & legal[:, None, :] & (truth[:, :, None] > truth[:, None, :])
    )
    good = int((r & useful).sum())
    wrong = int((r & useful.swapaxes(1, 2)).sum())
    ties = int(r.sum()) - good - wrong
    n = int((legal.sum(1) * (legal.sum(1) - 1) // 2).sum())
    tables["comparisons"].append(
        [
            group,
            name,
            n,
            int(useful.sum()),
            int(r.sum()),
            good,
            wrong,
            ties,
            n - int(r.sum()),
            int((r.any((1, 2)) & unresolved(r, legal).any((1, 2))).sum()),
        ]
    )


def examine(group, x, legal, truth, terminal, reply, extra):
    assert np.array_equal(legal, truth >= 0)
    assert (truth[terminal.any(2) & (x.min(2) == -10000)] <= 1).all()
    i = np.arange(len(x))
    top, features = pilot(x, legal)
    score = expit(features @ np.loadtxt(root / "predictor.txt"))
    correct = truth == truth.max(1, keepdims=True)
    focus = (legal & ~correct).any(1)
    immediate = ((reply[:, :, 0] < 0) & legal & (x[:, :, 0] > 0)).any(1)
    error = ~correct[i, top]
    later = reversal(x, legal, top)
    assert len(x) == len(legal)
    for target, y, mask in [
        ("reversal", later, legal.sum(1) > 1),
        ("outcome", error, focus),
        ("no_immediate_win", error, focus & ~immediate),
    ]:
        ids = np.flatnonzero(mask)
        high = ids[np.argsort(-score[ids], kind="stable")[: len(ids) // 5]]
        low = ids[np.argsort(score[ids], kind="stable")[: len(ids) // 5]]
        tables["confidence"].append(
            [
                group,
                target,
                len(ids),
                int(y[mask].sum()),
                auc(y[mask], score[mask]),
                auc(y[mask], -features[mask, 3]),
                auc(y[mask], features[mask, 4]),
                round(score[mask].mean(), 5),
                len(high),
                int(y[high].sum()),
                int(y[low].sum()),
            ]
        )
    best = np.where(legal[:, :, None], x, -20000).argmax(1)
    for label, tests in [
        ("pilot", best[:, :2]),
        ("four", best[:, :4]),
        ("challenged", best[:, [0, 1, 6, 7]]),
    ]:
        agree = (tests == tests[:, :1]).all(1)
        tables["consensus"].append(
            [
                group,
                label,
                focus.sum(),
                (error & focus).sum(),
                (agree & focus).sum(),
                (agree & error & focus).sum(),
                (~agree & focus).sum(),
                (~agree & error & focus).sum(),
            ]
        )
    for label, cols in [("repeat", [2, 3]), ("challenge", [6, 7])]:
        values = x[:, :, cols].mean(2)
        contradict = (np.where(legal, values, -20000).max(1) - values[i, top]) > 1000
        # Every trial in this comparison used the same first two pilots.
        q = np.where(legal, x[:, :, [0, 1, *cols]].mean(2), -20000)
        changed = ~correct[i, q.argmax(1)]
        forced = (terminal[i, top][:, cols] & (x[i, top][:, cols] == -10000)).any(1)
        new = forced & ~(terminal[i, top][:, :2] & (x[i, top][:, :2] == -10000)).any(1)
        assert (truth[i[new], top[new]] == 0).all()
        tables["challenge"].append(
            [
                group,
                label,
                focus.sum(),
                error.sum(),
                (contradict & error).sum(),
                (contradict & focus & ~error).sum(),
                (error & ~changed).sum(),
                (~error & changed).sum(),
                changed.sum(),
                new.sum(),
                (new & focus).sum(),
            ]
        )
        for k in i[new]:
            h = next(
                h for h in cols if terminal[k, top[k], h] and x[k, top[k], h] == -10000
            )
            tables["counterexamples"].append(
                [group, label, k, top[k], reply[k, top[k], h], int(focus[k])]
            )
    rel = {
        name: static(x, legal, name)
        for name in ("binary", "mean", "supported", "challenge", "uniform")
    }
    rel.update(extra)
    for name, r in rel.items():
        coverage(group, name, r, truth, legal)
    for name in ("supported", "challenge", "uniform", "info", "carry"):
        r = rel[name]
        unknown = unresolved(r, legal)
        # For the same third action C, neither A:C nor B:C has a target.
        isolated = r & (unknown @ unknown)
        coverage(group, name + "_open_third", isolated, truth, legal)
        if name == "supported":
            for k, a, b in zip(*np.where(isolated)):
                c = np.flatnonzero(unknown[k, a] & unknown[k, b])[0]
                cols = [a, b, c]
                if truth[k, a] > truth[k, b] and not rel["binary"][k, a, b]:
                    values = x[k, cols, :4]
                    tables["example"].append(
                        [group, k, a, b, c, *truth[k, cols], *values.flatten()]
                    )
                    break
    for left, right in [
        ("binary", "supported"),
        ("supported", "challenge"),
        ("random", "info"),
        ("info", "carry"),
    ]:
        coverage(
            group, right + "_only_vs_" + left, rel[right] & ~rel[left], truth, legal
        )


def labels(path, seq):
    data = dict(row.split() for row in lines(path))
    return np.array([["XLDW".index(c) - 1 for c in data[s]] for s in seq])


def feedback(b, keep, truth):
    # Reproduce the three schedules on the separate family panel, with four
    # consecutive groups of 64 openings and all their alternative continuations.
    study.lab = lab / "exam"
    study.lab.mkdir(exist_ok=True)
    try:
        extra = {}
        for arm in ["info", "random", "carry"]:
            first = 0
            prev = None
            for t in range(1, 5):
                n = int((b.stage < t).sum())
                r, trace = study.schedule(b, 0, t, arm, n, first, prev)
                if first and arm == "carry":
                    old = unresolved(prev, b.legal[:first])
                    newly = r[:first] & old
                    coverage(
                        "family",
                        "revisit_" + str(t),
                        newly[keep[:first]],
                        truth[:first][keep[:first]],
                        b.legal[:first][keep[:first]],
                    )
                first = n
                prev = r
            extra[arm] = prev[keep]
        return extra
    finally:
        study.lab = lab


def run():
    used = set().union(*(seen(s) for s in range(301001, 301004)))
    b = Bank(0)
    b.stage = np.array([int(row.split()[1]) // 64 for row in lines("paths.txt")])
    assert (np.diff(b.stage) >= 0).all()
    keep = np.zeros(len(b.s), bool)
    for i, s in enumerate(b.s):
        k = key(s)
        if k in used or len(s) == 6:
            continue
        used.add(k)
        keep[i] = True
    exact = labels("family-labels.txt", b.s)
    tables["ordering"] = audit(b, keep, exact)
    extra = feedback(b, keep, exact)
    examine(
        "family",
        b.value[keep],
        b.legal[keep],
        exact[keep],
        b.end[keep],
        b.reply[keep],
        extra,
    )
    names = {"family": np.array(b.s)[keep]}
    parts = defaultdict(list)
    for seed in range(301001, 301004):
        b = Bank(seed)
        ids = {}
        for i, s in enumerate(b.s):
            ids.setdefault(s, i)
        seq = [
            s for r in lines(f"pairs-{seed}.txt") for s in (r.split()[0], r.split()[3])
        ]
        take = [ids[s] for s in seq]
        assert (b.stage[take] < 4).all()
        for name in ("s", "value", "legal", "end", "reply"):
            parts[name].extend(np.array(getattr(b, name))[take])
        for arm in ["info", "random", "carry"]:
            counts = np.fromfile(lab / f"{arm}-{seed}-4.u8", dtype=np.int8).reshape(
                -1, 7
            )[take]
            parts[arm].extend(relations(*bounds(b.value[take], counts), b.legal[take]))
    names["conflicts"] = parts["s"]
    examine(
        "conflicts",
        np.array(parts["value"]),
        np.array(parts["legal"]),
        labels("conflict-labels.txt", parts["s"]),
        np.array(parts["end"]),
        np.array(parts["reply"]),
        {arm: np.array(parts[arm]) for arm in ("random", "info", "carry")},
    )
    import runpy

    winner = runpy.run_path("scripts/cup-audit.py")["winner"]
    for row in tables["example"]:
        row[1] = names[row[0]][row[1]]
    for row in tables["counterexamples"]:
        row[2] = names[row[0]][row[2]]
        assert winner(row[2] + str(row[3]) + str(row[4])) == 1 - len(row[2]) % 2
    headers = {
        "ordering": "rule subset model consequential_correct expressed gained lost",
        "example": "population prefix a b c outcome_a outcome_b outcome_c a1 a2 a3 a4 b1 b2 b3 b4 c1 c2 c3 c4",
        "comparisons": "population arm legal_pairs unequal targets correct reversed tied unresolved mixed_boards",
        "challenge": "population arm consequential pilot_errors detected false_alarms repaired damaged errors new_terminal_losses consequential_new_losses",
        "consensus": "population trials consequential pilot_errors agree agree_errors disagree disagree_errors",
        "counterexamples": "population arm prefix action reply consequential",
        "confidence": "population target n events auc margin_auc disagreement_auc mean_risk fifth high_events low_events",
    }
    for name, header in headers.items():
        with (root / f"{name}.csv").open("w") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(header.split())
            out.writerows(tables[name])


if __name__ == "__main__":
    run()
