"""Transfer priorities only. No solver-derived feature or label."""

import sys
from random import Random
from collections import Counter
from bisect import bisect_right
from time import process_time
from learners import load, write, lab, frozen, teach, games

sys.path.insert(0, "foundation/night")
from qualification import certify, check_seal, trajectory

sys.path.insert(0, "foundation/coexist")
from fit import nominate, delta


def trial(g, h):
    panel = teach(g, h, "incremental")
    d, q = (panel[k]["rows"] for k in ("discovery", "qualification"))
    columns = [sorted(r["features"][j] for r in d) for j in range(15)]
    log = []
    for source in range(3):
        fit = load(frozen(g, source, "incremental"))
        for t, e in zip(fit["steps"], fit["programs"][-1]["entries"], strict=True):
            r = e["rule"]
            log.append(((r["feature"], r["cut"], r["above"]), t))
    full = [a for a, _ in log]
    useful = [a for a, t in log if t["accepted"]]
    strength = Counter()
    for a, t in log:
        strength[a] += t["qualification"]["net"]

    def support(a):
        j, cut, _ = a
        n = bisect_right(columns[j], cut)
        return min(n, len(d) - n)

    indexed = sorted(dict.fromkeys(full), key=support, reverse=True)
    vocab = sorted(
        set(full)
        | {
            (j, col[i * len(col) // 32], v)
            for j, col in enumerate(columns)
            for i in range(1, 32)
            for v in [False, True]
        }
    )
    fill = Random(934000 + h).sample(vocab, len(vocab))
    orders = dict(
        empty=[],
        full=Random(935000 + h).sample(full, len(full)),
        recent=full[-16:][::-1],
        indexed=indexed,
        successful=useful[::-1],
        independent=sorted(strength, key=strength.get, reverse=True),
        exhaustive=vocab,
    )
    result = {}
    for mode, prior in orders.items():
        offers = list(dict.fromkeys(prior + fill))[
            : len(vocab) if mode == "exhaustive" else 16
        ]
        start = process_time()
        n = nominate(offers, d)
        seconds = process_time() - start
        entries = []
        net = 0
        if n["rule"] is not None:
            j, c, v = n["rule"]
            net = sum(delta(r) for r in q if (r["features"][j] > c) == v)
            if net > 0:
                entries.append(
                    dict(
                        rule=dict(
                            parent=None, feature=j, cut=c, above=v, challenge=True
                        ),
                        authority=dict(execution=True, discovery=False),
                        accepted=True,
                    )
                )
        print(g, h, mode, seconds, flush=True)
        result[mode] = dict(
            n,
            net=net,
            offers=offers,
            program=dict(game=panel["discovery"]["game"], entries=entries),
        )
    return dict(
        source_proposals=len(log),
        source_gain_evaluations=sum(t["examined"] for _, t in log),
        index_values_sorted=len(d) * 15,
        index_lookups=len(indexed),
        modes=result,
    )


if __name__ == "__main__":
    check_seal()
    records = {f"{g}{h}": trial(g, h) for g in games for h in range(3, 6)}
    write(lab / "prior-frozen.json", records)
    report = {}
    for label, r in records.items():
        g = label[0]
        for j in range(2):
            paths = [tuple(p) for p in load(lab / f"{g}{j}-panel.json")["ends"]]
            base = set(load(lab / f"{g}{j}-outcomes.gz")["base"])
            report[f"{label}-{j}"] = {
                k: trajectory(base, [certify(g, paths, v["program"])])[0]
                for k, v in r["modes"].items()
            }
    write(lab / "prior-report.gz", report)
