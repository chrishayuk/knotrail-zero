"""Generate the detailed, panel-specific qualification appendix."""

from verify import load
from statistics import mean


def bounds(xs):
    v, lo, hi = xs
    return f"{v:.2f} [{lo:.2f}, {hi:.2f}]"


def tables():
    data = load("summary.gz")
    print("# Frozen comparison tables\n")
    print(
        "Panels c0 and c1 use Connect Four, o0 and o1 use Othello. Deltas compare to the incumbent. Each interval uses a normal approximation over 512 independent endgame roots or 128 colour pairs, averaging the six fits within each unit. Intervals describe these fixed fits. They do not quantify training uncertainty. Explore differences between fits in the final columns. All scores include half points for draws.\n"
    )
    print("## Guarantees under repeated search-free decisions\n")
    print(
        "Gains and losses are mean counts per history from the original player. Net differences are in percentage points of all 512 roots. Histories 0–2 and 3–5 are separate teaching cohorts.\n"
    )
    print(
        "| Panel | Policy | Start | New | Lost | Net pp [95% CI] | Net counts by history |"
    )
    print("|---|---|---:|---:|---:|---|---|")
    for label, d in data.items():
        z = d["policies"]
        for name, r in z["methods"].items():
            print(
                f"| {label} | {name} | {z['base']} | {mean(r['gain']):.2f} | {mean(r['loss']):.2f} | {bounds(r['ci'])} | {r['net']} |"
            )
    print("\n## Complete games\n")
    print(
        "| Panel | Opponent | Policy | Score % [95% CI] | Paired delta pp [95% CI] | Scores by fit % |"
    )
    print("|---|---|---|---|---|---|")
    for label, d in data.items():
        for opp in ["direct", "arena" if label[0] == "c" else "uct300"]:
            for name, r in d[opp].items():
                print(
                    f"| {label} | {opp} | {name} | {bounds(r['score'])} | {bounds(r['delta'])} | {', '.join('%.2f'%x for x in r['scores'])} |"
                )
    print("\n## Root diagnosis\n")
    print(
        "Only disagreements. Accuracy and balanced accuracy use A failing as the positive class. Precision pools counts to handle silent histories. Gain and loss refer to committing to B. Probe gain is for using sampled evidence after an alarm. All probe losses are zero.\n"
    )
    print(
        "| Panel | Gate | Alerts | Accuracy % | Balanced % | Precision % | Recall % | Specificity % | New | Lost | Probe gain |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for label, d in data.items():
        for name, r in d["means"].items():
            prec = r["pooled_precision"]
            p = "—" if prec is None else f"{100*prec:.1f}"
            print(
                f"| {label} | {name} | {r['alarms']:.2f} | {100*r['accuracy']:.1f} | {100*r['balanced']:.1f} | {p} | {100*r['recall']:.1f} | {100*r['specificity']:.1f} | {r['gain']:.2f} | {r['loss']:.2f} | {r['safe_gain']:.2f} |"
            )
    print("\n## Matched intervention counts\n")
    print(
        "Uniform random means sampling exactly as many disagreements as the fitted alarm flagged, without replacement. The table uses its analytic expectation per history. Confidence uses the same count. Surplus is alarm hits above random per 100 disagreements with a root-level covariance interval. The avoidability and optimal-play breakdowns are exploratory. Missing events have zero examples.\n"
    )
    print(
        "| Panel | Event | All | Eligible | Hits by fit | Random | Confidence | Surplus pp [95% CI] |"
    )
    print("|---|---|---:|---:|---|---:|---:|---|")
    for label, d in data.items():
        for event, e in d["events"].items():
            print(
                f"| {label} | {event} | {e['count']} | {e['eligible']} | {e['found']} | {e['random']:.2f} | {e['confidence']:.2f} | {bounds(e['surplus_pp'])} |"
            )
    print("\n## Registered priority replay\n")
    print(
        "No rules from this offline control enter any of the 48 players. Source cost is shared within game. Each list contains downstream histories 3–5. Counts include offers made, regardless of admission.\n"
    )
    freezes = load("prior-frozen.json")
    results = load("prior-report.gz")
    print("| Panel | Order | Offers | Granted | Gains | Losses |")
    print("|---|---|---|---|---|---|")
    for label in data:
        g, j = label
        ids = [g + str(h) for h in (3, 4, 5)]
        for mode in freezes[ids[0]]["modes"]:
            trials = [freezes[k]["modes"][mode] for k in ids]
            examined = [x["examined"] for x in trials]
            granted = [int(x["net"] > 0) for x in trials]
            rows = [results[k + "-" + j][mode] for k in ids]
            print(
                f"| {label} | {mode} | {examined} | {granted} | {[len(v['gained_from_base']) for v in rows]} | {[len(v['lost_from_base']) for v in rows]} |"
            )


if __name__ == "__main__":
    tables()
