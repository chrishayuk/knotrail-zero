"""Grid-replay the championship and compute paired results after the freeze."""

from collections import Counter, defaultdict
import runpy
import numpy as np
from privileged_data import key, split
from represent2_scores import table
from represent2_freeze import original, neural
from represent2_depth import root, lab

ref = runpy.run_path("scripts/cup-audit.py")
interval = ref["interval"]


def ci(values):
    return interval(np.asarray(values, float).tolist())


def games(cfg):
    starts = (root / "openings.txt").read_text().splitlines()
    train, _ = split()
    known = {key(r.split()[1]) for _, _, r in train}
    own = {
        key(r.split()[1])
        for p in (lab / "autonomous").glob("*.txt")
        if p.stem.isnumeric()
        for r in p.read_text().splitlines()
    }
    assert len(starts) == len(set(map(key, starts))) == 512
    assert all(key(s) not in known | own for s in starts)
    rows = []
    aliases = cfg["alias"]
    checks = []
    for tag in ["arena", "mcts"]:
        raw = {}
        clean = {}
        play = {}
        student = {}
        for line in (root / f"games-{tag}.txt").read_text().splitlines():
            a, n, name, k, w, d, losses, points, *transcripts = line.split()
            assert (a, n, k) == (
                ("ARENA", "0", "0") if tag == "arena" else ("mcts", "100", "0")
            )
            assert name not in raw and len(points) == len(transcripts) == 1024
            assert [points.count(v) for v in "210"] == list(map(int, [w, d, losses]))
            scores = []
            ok = []
            reference = own if name.startswith(("self-", "own-")) else known
            for i, (s, q) in enumerate(zip(transcripts, points)):
                scores.append(ref["check_game"](i, s, int(q), starts))
                ok.append(not any(key(s[:t]) in reference for t in range(6, len(s))))
                for t in range(6, len(s)):
                    if (i + t) % 2 == 0:
                        identity = (s[:t], i if tag == "mcts" else 0)
                        assert play.setdefault(identity, s[t]) == s[t]
                    else:
                        identity = (name, s[:t])
                        assert student.setdefault(identity, s[t]) == s[t]
            raw[name] = np.array(scores)
            clean[name] = np.array(ok).reshape(-1, 2).all(1)
        assert list(raw) == cfg["matches"]
        paired = {k: np.array(ref["score"](v.tolist())) for k, v in raw.items()}
        checks.append([tag, len(raw), len(raw) * len(points), len(play), len(student)])
        print("verified", checks[-1])
        table(
            "pairs-" + tag,
            "opening " + " ".join(paired),
            [[s, *[paired[k][i] for k in paired]] for i, s in enumerate(starts)],
        )
        for name, x in paired.items():
            y = raw[name]
            old = "refit-local"
            use = clean[name] & clean[old]
            rows.append(
                [
                    tag,
                    name,
                    *[int((y == q).sum()) for q in (2, 1, 0)],
                    *ci(x),
                    *ci(x - paired[old]),
                    *ci(x - paired[aliases["matched-0"]]),
                    *ci(x - paired[neural]),
                    int(use.sum()),
                    *ci(x[use]),
                    *ci((x - paired[old])[use]),
                    50 * y[1::2].mean(),
                    50 * y[::2].mean(),
                ]
            )
    table(
        "games",
        "opponent model wins draws losses pct low high vs_local local_low local_high vs_matched match_low match_high vs_neural net_low net_high clean_n clean_pct clean_lo clean_hi clean_delta clean_delta_lo clean_delta_hi as_first as_second",
        rows,
    )
    table(
        "referee", "opponent entrants games opponent_prefixes student_prefixes", checks
    )


def grouped(d, eligible, clusters):
    # Ratio of totals. Influence per opening includes all its sampled turns.
    n = int(eligible.sum())
    values = np.bincount(clusters, weights=d * eligible, minlength=512)
    count = np.bincount(clusters, weights=eligible, minlength=512)
    rate = values.sum() / n
    se = np.sqrt(512 / 511 * np.square(values - rate * count).sum()) / n
    return [round(x * 100, 5) for x in (rate, rate - 1.96 * se, rate + 1.96 * se)]


def source():
    return [s.split() for s in (lab / "fresh.txt").read_text().splitlines()]


def positions(cfg):
    from represent2_exam import populations

    panels = populations()
    acts = {
        name: np.array(list(map(int, line)), int)
        for name, line in (
            r.split() for r in (root / "decisions.txt").read_text().splitlines()
        )
    }
    assert list(acts) == cfg["panels"] + ["ARENA"]
    assert all(len(a) == sum(map(len, panels.values())) for a in acts.values())
    start = 0
    rows = []
    changes = []
    consistency = []
    estimated = []
    saved = {}
    for group, panel in panels.items():
        n = len(panel)
        y = np.array([["XLDW".index(i) - 1 for i in v] for s, v in panel])
        best = y.max(1)
        con = ((y >= 0) & (y < best[:, None])).any(1)
        plen = np.array([len(s) for s, _ in panel])
        ar = np.arange(n)
        labels = {}
        masks = {"all": np.ones(n, bool)}
        for t, (lo, hi) in enumerate(((0, 12), (12, 20), (20, 26), (26, 43))):
            masks[["early", "middle", "late", "end"][t]] = (plen >= lo) & (plen < hi)
        if group == "fresh":
            corpus = source()
            assert [s for _, _, s in corpus] == [s for s, _ in panel]
            clusters = np.array([int(v[0]) for v in corpus])
            families = np.array([v[1] for v in corpus])
            for tag in np.unique(families):
                masks[tag] = families == tag
        for name, allmoves in acts.items():
            a = allmoves[start : start + n]
            got = y[ar, a]
            assert min(got) >= 0
            ok = got == best
            labels[name] = ok.astype(int)
            if group == "fresh":
                saved[name] = (a, ok)
                estimated.append(
                    [name, "accuracy", int(con.sum()), *grouped(ok, con, clusters)]
                )
            if group == "reverse":
                orig, good = saved[name]
                consistency.append(
                    [
                        name,
                        int(con.sum()),
                        int(((orig == 6 - a) & con).sum()),
                        int((good & con).sum()),
                        int((good & ok & con).sum()),
                        int((ok & ~good & con).sum()),
                    ]
                )
            for label, mask in masks.items():
                selected = mask & con
                if selected.any():
                    rows.append(
                        [
                            group,
                            name,
                            label,
                            mask.sum(),
                            selected.sum(),
                            (selected & ok).sum(),
                            round(100 * ok[selected].mean(), 5),
                            (selected & (best == 2) & (got == 1)).sum(),
                            (selected & (best == 2) & (got == 0)).sum(),
                            (selected & (best == 1) & (got == 0)).sum(),
                        ]
                    )
        if group == "public":
            assert int(labels["ARENA"].sum()) == 6026
        for baseline in ("refit-local", cfg["alias"]["matched-0"], neural, "ARENA"):
            for name, z in labels.items():
                d = z - labels[baseline]
                changes.append(
                    [
                        group,
                        name,
                        baseline,
                        con.sum(),
                        (d > 0).sum(),
                        (d < 0).sum(),
                        round(100 * d[con].mean(), 5),
                    ]
                )
                if group == "fresh":
                    estimated.append(
                        [name, baseline, int(con.sum()), *grouped(d, con, clusters)]
                    )
        start += n
    table(
        "accuracy",
        "sample model stratum total consequential optimal pct win_draw win_loss draw_loss",
        rows,
    )
    table("changes", "sample model reference consequential gains losses delta", changes)
    table(
        "reflection",
        "model consequential mirrored_moves correct retained gained",
        consistency,
    )
    table("fresh-intervals", "model reference n pct low high", estimated)


def proofs(cfg):
    from represent2_exam import proof_cases

    roots = proof_cases()
    sets = defaultdict(set)
    calls = Counter()
    records = defaultdict(list)
    for row in (root / "proofs.txt").read_text().splitlines():
        model, s, flag, n, path = row.split()
        calls[model] += int(n)
        records[model].append(s)
        if flag == "W":
            assert path == "-"
            sets[model].add(s)
        else:
            assert flag == "F" and path.startswith(s)
            win = ref["winner"](path)
            assert win is None or win != len(s) % 2
    assert list(records) == cfg["panels"] + ["ARENA"]
    assert all(r == roots for r in records.values())
    inventory = set.union(*(sets[k] for k in original))
    base = sets["refit-local"]
    text = []
    for model in records:
        group = sets[model]
        text.append(
            [
                model,
                len(roots),
                len(group),
                len(group & base),
                len(base - group),
                len((group - base) & inventory),
                len(group - inventory),
                calls[model],
            ]
        )
    table(
        "strategies",
        "model roots guaranteed retained lost recovered new_to_inventory policy_calls",
        text,
    )
    history = set()
    prior = set()
    series = []
    for k in ["step-8", "step-32", "step-128", "step-512", "spread"]:
        now = sets[cfg["alias"][k]]
        series.append(
            [
                k,
                len(now),
                len(now & prior),
                len(prior - now),
                len((now - prior) & history),
                len(now - history),
            ]
        )
        prior = now
        history = history | now
    table("sequence", "student total retained lost recovered first_seen", series)
    print("original inventory", len(inventory), "root count", len(roots))


if __name__ == "__main__":
    from represent2_exam import config
    import sys

    cfg = config()
    for name in sys.argv[1:]:
        {"games": games, "positions": positions, "proofs": proofs}[name](cfg)
