"""Measured results. Average histories before computing board-level uncertainty."""

import statistics as st
import gzip
import json
from pathlib import Path


def load(name):
    f = Path(__file__).parent / "results" / name
    return json.loads(
        gzip.decompress(f.read_bytes()) if name.endswith(".gz") else f.read_bytes()
    )


def ci(xs, scale=1):
    mu = st.mean(xs) * scale
    w = 1.96 * st.stdev(xs) * scale / len(xs) ** 0.5
    return f"{mu:.2f} [{mu-w:.2f}, {mu+w:.2f}]"


def panel(j):
    p = load(f"panel{j}.gz")
    w = {k: set(v["wins"]) for k, v in p["models"].items()}
    a, b = w["A"], w["B"]
    y = p["signals"]
    all_ids = set(range(512))
    fail = all_ids - a
    possible = {i for i, s in enumerate(y) if max(s["optimal"].values()) == 1}
    assert a | b <= possible
    splits = [len(y[i]["split"][0]) // 2 + 1 for i in b - a]
    witness = {
        i
        for i, s in enumerate(y)
        if any(u <= 0 < v for u, v in zip(s["y"][::2], s["y"][1::2]))
    }
    assert not a & witness
    print(f"\n## Panel {j}\n")
    print(
        f"A guarantees {len(a)} wins and B guarantees {len(b)}. B alone wins {len(b-a)}. The first consequential divergence occurs at own turns 1 to 4 with counts {[splits.count(i) for i in range(1,5)]}. The witness gate adds {len(b&witness)} with zero losses.\n"
    )
    print(
        "| Selector | Mean gains | Mean losses | Net pp vs A [95% CI] | Net counts by history |"
    )
    print("|---|---:|---:|---|---|")

    def outcomes(k):
        return [w[k + str(h)] for h in range(6)]

    for k in (
        "strict",
        "neutral",
        "commit",
        "renew",
        "two",
        "release",
        "reverse",
        "repairs",
        "commit vs renew",
    ):
        first = outcomes(k.split()[0])
        second = outcomes("renew") if " vs " in k else [a] * 6
        gains = [len(u - v) for u, v in zip(first, second)]
        lost = [len(v - u) for u, v in zip(first, second)]
        xs = [
            st.mean(int(i in u) - int(i in v) for u, v in zip(first, second))
            for i in range(512)
        ]
        print(
            f"| {k} | {st.mean(gains):.2f} | {st.mean(lost):.2f} | {ci(xs,100)} | {[g-loss for g,loss in zip(gains,lost)]} |"
        )
    print(
        "\nThe final row compares the same fitted selector under two execution rules. Expectations below are exact uniform draws at the same intervention count for each history.\n"
    )
    print(
        "| Selector | Event | Opportunities | Selected | Found | Random | Surplus pp [95% CI] |"
    )
    print("|---|---|---:|---:|---:|---:|---|")
    for k in ("alarm", "relative", "repair"):
        selectors = [set(p["predictions"][k + str(h)]) for h in range(6)]
        rates = [st.mean(i in sel for sel in selectors) for i in range(512)]
        avg = st.mean(rates)
        for name, cases in [
            ("unwinnable", all_ids - possible),
            ("fixable", possible - a),
            ("A fails", fail),
            ("B repairs", b - a),
            ("B harms", a - b),
        ]:
            hits = st.mean(len(sel & cases) for sel in selectors)
            diffs = [
                (v - avg) * (int(i in cases) - len(cases) / 512)
                for i, v in enumerate(rates)
            ]
            print(
                f"| {k} | {name} | {len(cases)} | {512*avg:.2f} | {hits:.2f} | {avg*len(cases):.2f} | {ci(diffs,100)} |"
            )


def scores(pairs):
    return [50 + 25 * sum(game[1] for game in pair) for pair in pairs]


def games():
    print("\n## Search-free whole games against A\n")
    print(
        "| Method | First 64 pairs | Second 64 pairs | Overall % [95% CI] | Scores by fit |\n|---|---:|---:|---|---|"
    )
    for role, histories in load("direct.gz").items():
        groups = [scores(h) for h in histories]
        xs = list(map(st.mean, zip(*groups)))
        print(
            f"| {role} | {st.mean(xs[:64]):.2f} | {st.mean(xs[64:]):.2f} | {ci(xs)} | {[round(st.mean(z),2) for z in groups]} |"
        )
    print("\n## Guided pilot against Foundation 1 Guided\n")
    print(
        "| Player | First 64 pairs | Second 64 pairs | Overall % [95% CI] | CPU ms per move, trial / rival | Mean sims, trial / rival | Probe calls | Probe lines | Probe CPU s |\n|---|---:|---:|---|---|---|---:|---:|---:|"
    )
    by = {}
    for role, items in load("guided.gz").items():
        xs = by[role] = scores([r["pair"] for r in items])
        sides = [[], []]
        for r in items:
            for seat, (_, _, log) in enumerate(r["pair"]):
                for i, step in enumerate(log):
                    if step[1] > 0:
                        sides[int(i % 2 != seat)].append(step)
        cpu = [st.mean(t[1] for t in s) / 1000 for s in sides]
        sims = [st.mean(t[0] for t in s) for s in sides]
        print(
            f"| {role} | {st.mean(xs[:64]):.2f} | {st.mean(xs[64:]):.2f} | {ci(xs)} | {cpu[0]:.4f} / {cpu[1]:.4f} | {sims[0]:.1f} / {sims[1]:.1f} | {sum(t[3]>0 for t in sides[0])} | {sum(t[3] for t in sides[0])} | {sum(t[4] for t in sides[0])/1e6:.3f} |"
        )
    for k in ("renew", "static", "literal"):
        print(
            f"\nCommit minus {k}, paired pp {ci([a-b for a,b in zip(by['commit'],by[k])])}."
        )


if __name__ == "__main__":
    print(
        "# Repair qualification tables\n\nIntervals are normal approximations over independent boards or colour pairs, conditional on frozen fits. Repeated fits share assessment boards. One half point for a draw. No correction for multiple exploratory tests."
    )
    for j in range(2):
        panel(j)
    games()
